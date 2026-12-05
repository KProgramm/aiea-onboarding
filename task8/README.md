# Task 8 - LangChain

This is my Logic-LM from Task 5 rebuilt with LangChain. It answers yes/no questions about my course KB and prints a trace that shows how it got the answer.

How it works:
- The question goes to a retriever that pulls the KB clauses that match it best (BM25 keyword search). All the rules are always included and then the closest facts get added. This is the RAG part.
- A LangChain chain (prompt | Gemini | JSON parser) turns the question and the retrieved context into one Prolog goal, like can_take(maya, cse30)
- The goal gets checked. If it uses a predicate that isn't in the KB, has the wrong number of arguments, or has a variable in it, the error goes back into the chain and Gemini tries again (up to 3 times)
- My backward chainer from Task 7 proves the goal
- If it's true it prints the proof tree. If it's false it prints which part of the rule failed

Files:
- logic_chain.py is the main program
- retriever.py is the RAG retriever over the KB
- backward.py is my backward chainer from Task 7
- kb.pl is the KB (20 facts, 5 rules)
- questions.json has 10 test questions with the right answers
- results.json is the output from my run

To run it:

```
pip install langchain-core langchain-google-genai rank_bm25
export GEMINI_API_KEY=your_key_here
python3 logic_chain.py
python3 logic_chain.py --question "Can Maya take CSE 12?"
```

`python3 logic_chain.py --mock` runs it without an API key using fake LLM answers. Question 3 in the mock gives a bad predicate on purpose to test the retry.

Example output:

```
Q4: Does CSE 130 eventually require CSE 20?
  goal: requires(cse130, cse20)
  answer: true
    requires(cse130, cse20)
      prereq(cse130, cse101)
      requires(cse101, cse20)
        prereq(cse101, cse30)
        requires(cse30, cse20)
          prereq(cse30, cse20)

Q10: Can Maya take CSE 101?
  goal: can_take(maya, cse101)
  answer: false
    could not prove can_take(maya, cse101)
      rule failed at: not missing_prereq(maya, cse101, _)
```
