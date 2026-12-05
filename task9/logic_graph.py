import json
import os
import sys
import time
from typing import TypedDict

from langchain_core.messages import AIMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph

from backward import load_kb, parse_atom, print_proof, prove, prove_all, rename, show, unify_args
from retriever import Retriever

MAX_TRIES = 3
MAX_RETRIEVALS = 2

judge_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You check if some facts and rules from a knowledge base are enough to answer a question. "
     "Look at the people and courses in the question and see if the context has facts about them. "
     'Reply with JSON only, like {{"relevant": true, "missing": ""}} or '
     '{{"relevant": false, "missing": "facts about what maya has completed"}}'),
    ("human", "Context:\n{context}\n\nQuestion: {question}"),
])

formulate_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You turn yes/no questions into one Prolog goal. "
     "First think step by step about which rule in the context answers the question, then write the goal. "
     "Only use predicates that are in the context. "
     "Courses and names are lowercase, like cse101 or maya. "
     "The goal can't have any variables and shouldn't end with a period. "
     'Reply with JSON only, like {{"reasoning": "...", "goal": "completed(krish, cse30)"}}'),
    ("human", "Context:\n{context}\n\nQuestion: {question}{feedback}"),
])


class State(TypedDict):
    question: str
    context: str
    retrievals: int
    relevant: bool
    missing: str
    reasoning: str
    goal: str
    feedback: str
    tries: list
    result: object
    trace: object


def get_llm(mock_plan):
    if mock_plan is None:
        model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
        return ChatGoogleGenerativeAI(model=model, max_retries=6)

    judged = {}

    def fake(prompt_value):
        text = prompt_value.to_string()
        question = text.split("Question: ")[1].split("\n")[0].strip()
        plan = mock_plan[question]
        if "check if some facts" in text:
            judged[question] = judged.get(question, 0) + 1
            if plan.get("judge_no") and judged[question] == 1:
                return AIMessage(content=json.dumps({"relevant": False, "missing": plan["judge_no"]}))
            return AIMessage(content=json.dumps({"relevant": True, "missing": ""}))
        if plan.get("bad_first") and "didn't work" not in text:
            return AIMessage(content=json.dumps({"reasoning": "guess", "goal": plan["bad_first"]}))
        return AIMessage(content=json.dumps({"reasoning": "use the matching rule", "goal": plan["goal"]}))

    return RunnableLambda(fake)


def check_goal(goal_text, rules):
    arg_counts = {}
    for head, body in rules:
        arg_counts[head[1]] = len(head[2])
    goal = parse_atom(goal_text)
    name = goal[1]
    args = goal[2]
    if name not in arg_counts:
        raise ValueError("unknown predicate " + name)
    if len(args) != arg_counts[name]:
        raise ValueError(name + " takes " + str(arg_counts[name]) + " arguments")
    for a in args:
        if a[0].isupper() or a[0] == "_":
            raise ValueError("the goal has a variable in it")
    return goal


def why_false(goal, rules):
    lines = ["could not prove " + show(goal, {})]
    for rule in rules:
        if rule[0][1] != goal[1] or len(rule[1]) == 0:
            continue
        head, body = rename(rule)
        theta = unify_args(head[2], goal[2], {})
        if theta is None:
            continue
        for i in range(len(body)):
            proofs = prove_all(body[: i + 1], rules, theta, 0, 50)
            if next(proofs, None) is None:
                lines.append("  rule failed at: " + show(body[i], theta))
                break
    if len(lines) == 1:
        lines.append("  no matching fact")
    return lines


def build_graph(llm, retriever, rules):
    judge_chain = judge_prompt | llm | JsonOutputParser()
    formulate_chain = formulate_prompt | llm | JsonOutputParser()

    def retrieve(state):
        k = 6 + 6 * state["retrievals"]
        query = state["question"] + " " + state["missing"]
        context = retriever.get_context(query, k)
        return {"context": context, "retrievals": state["retrievals"] + 1}

    def judge(state):
        out = judge_chain.invoke({"context": state["context"], "question": state["question"]})
        relevant = bool(out.get("relevant"))
        if relevant:
            return {"relevant": True}
        return {"relevant": False, "missing": str(out.get("missing", ""))}

    def after_judge(state):
        if not state["relevant"] and state["retrievals"] < MAX_RETRIEVALS:
            return "retrieve"
        return "formulate"

    def formulate(state):
        out = formulate_chain.invoke({"context": state["context"], "question": state["question"],
                                      "feedback": state["feedback"]})
        goal_text = str(out.get("goal", "")).strip().rstrip(".")
        return {"goal": goal_text, "reasoning": str(out.get("reasoning", ""))}

    def check(state):
        tries = state["tries"] + [[state["goal"], None]]
        try:
            check_goal(state["goal"], rules)
        except Exception as e:
            tries[-1][1] = str(e)
            feedback = "\n\nYour last goal " + state["goal"] + " didn't work: " + str(e) + ". Try again."
            return {"tries": tries, "feedback": feedback}
        return {"tries": tries, "feedback": ""}

    def after_check(state):
        if state["tries"][-1][1] is None:
            return "reason"
        if len(state["tries"]) < MAX_TRIES:
            return "formulate"
        return "give_up"

    def reason(state):
        goal = parse_atom(state["goal"])
        proof = next(prove(goal, rules, {}), None)
        if proof is None:
            return {"result": False, "trace": why_false(goal, rules)}
        return {"result": True, "trace": proof[1]}

    def give_up(state):
        return {"result": None, "trace": ["gave up after 3 tries"]}

    graph = StateGraph(State)
    graph.add_node("retrieve", retrieve)
    graph.add_node("judge", judge)
    graph.add_node("formulate", formulate)
    graph.add_node("check", check)
    graph.add_node("reason", reason)
    graph.add_node("give_up", give_up)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "judge")
    graph.add_conditional_edges("judge", after_judge, ["retrieve", "formulate"])
    graph.add_edge("formulate", "check")
    graph.add_conditional_edges("check", after_check, ["reason", "formulate", "give_up"])
    graph.add_edge("reason", END)
    graph.add_edge("give_up", END)
    return graph.compile()


def run(question, app):
    start = {"question": question, "context": "", "retrievals": 0, "relevant": False, "missing": "",
             "reasoning": "", "goal": "", "feedback": "", "tries": [], "result": None, "trace": None}
    steps = []
    state = dict(start)
    for update in app.stream(start, {"recursion_limit": 40}):
        for node, change in update.items():
            steps.append(node)
            state.update(change)
    state["steps"] = steps
    return state


def print_result(r):
    print("  path: " + " -> ".join(r["steps"]))
    if r["retrievals"] > 1:
        print("  judge said context wasn't enough (" + r["missing"] + "), so it retrieved again")
    print("  reasoning: " + r["reasoning"])
    for goal_text, error in r["tries"]:
        if error:
            print("  goal: " + goal_text + "   [error: " + error + "]")
        else:
            print("  goal: " + goal_text)
    print("  answer: " + str(r["result"]).lower())
    if r["result"]:
        print_proof(r["trace"], 2)
    else:
        for line in r["trace"]:
            print("    " + line)


def main():
    mock = "--mock" in sys.argv
    questions = json.load(open("questions.json"))
    if "--question" in sys.argv:
        questions = [{"question": sys.argv[sys.argv.index("--question") + 1]}]

    mock_plan = None
    if mock:
        mock_plan = {}
        for q in questions:
            mock_plan[q["question"]] = q

    rules = load_kb("kb.pl")
    app = build_graph(get_llm(mock_plan), Retriever("kb.pl"), rules)

    if "--draw" in sys.argv:
        print(app.get_graph().draw_mermaid())
        return

    correct = 0
    results = []
    for i, q in enumerate(questions):
        r = run(q["question"], app)
        print("Q" + str(i + 1) + ": " + q["question"])
        print_result(r)
        if "expected" in q:
            if r["result"] == q["expected"]:
                correct += 1
                print("  correct")
            else:
                print("  wrong, expected " + str(q["expected"]).lower())
        print()
        results.append({"question": q["question"], "path": r["steps"], "reasoning": r["reasoning"],
                        "tries": r["tries"], "result": r["result"], "trace": r["trace"]})
        if not mock and len(questions) > 1:
            time.sleep(4)

    if len(questions) > 1:
        print(str(correct) + "/" + str(len(questions)) + " correct")
        if mock:
            json.dump(results, open("results_mock.json", "w"), indent=2)
        else:
            json.dump(results, open("results.json", "w"), indent=2)


main()
