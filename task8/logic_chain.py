import json
import os
import sys
import time

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from backward import load_kb, parse_atom, print_proof, prove, prove_all, rename, show, unify_args
from retriever import Retriever

MAX_TRIES = 3

prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You turn yes/no questions into one Prolog goal. "
     "Only use predicates that are in the context. "
     "Courses and names are lowercase, like cse101 or maya. "
     "The goal can't have any variables and shouldn't end with a period. "
     'Reply with JSON only, like {{"goal": "completed(krish, cse30)"}}'),
    ("human", "Context:\n{context}\n\nQuestion: {question}{feedback}"),
])


def get_llm(mock_answers):
    if mock_answers:
        return FakeListChatModel(responses=mock_answers)
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    return ChatGoogleGenerativeAI(model=model, max_retries=6)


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


def answer(question, chain, retriever, rules):
    context = retriever.get_context(question)
    feedback = ""
    tries = []
    for attempt in range(MAX_TRIES):
        output = chain.invoke({"context": context, "question": question, "feedback": feedback})
        goal_text = str(output.get("goal", "")).strip().rstrip(".")
        try:
            goal = check_goal(goal_text, rules)
        except Exception as e:
            tries.append([goal_text, str(e)])
            feedback = "\n\nYour last goal " + goal_text + " didn't work: " + str(e) + ". Try again."
            continue
        tries.append([goal_text, None])
        proof = next(prove(goal, rules, {}), None)
        if proof is None:
            return {"goal": goal_text, "result": False, "trace": why_false(goal, rules), "tries": tries}
        return {"goal": goal_text, "result": True, "trace": proof[1], "tries": tries}
    return {"goal": None, "result": None, "trace": ["gave up after 3 tries"], "tries": tries}


def print_result(r):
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

    mock_answers = []
    if mock:
        for q in questions:
            if "bad_first" in q:
                mock_answers.append(json.dumps({"goal": q["bad_first"]}))
            mock_answers.append(json.dumps({"goal": q["goal"]}))

    rules = load_kb("kb.pl")
    retriever = Retriever("kb.pl")
    chain = prompt | get_llm(mock_answers) | JsonOutputParser()

    correct = 0
    results = []
    for i, q in enumerate(questions):
        r = answer(q["question"], chain, retriever, rules)
        print("Q" + str(i + 1) + ": " + q["question"])
        print_result(r)
        if "expected" in q:
            if r["result"] == q["expected"]:
                correct += 1
                print("  correct")
            else:
                print("  wrong, expected " + str(q["expected"]).lower())
        print()
        r["question"] = q["question"]
        results.append(r)
        if not mock and len(questions) > 1:
            time.sleep(4)

    if len(questions) > 1:
        print(str(correct) + "/" + str(len(questions)) + " correct")
        if mock:
            json.dump(results, open("results_mock.json", "w"), indent=2)
        else:
            json.dump(results, open("results.json", "w"), indent=2)


main()
