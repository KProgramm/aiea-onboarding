# Task 9 - LangGraph

This is my Task 8 LangChain solution moved to LangGraph. It still answers yes/no questions about my course KB with a trace, but now each step is a node in a graph and the graph can loop back when something isn't good enough.

The graph:

```
retrieve -> judge -> formulate -> check -> reason
              |                    |
              v                    v
           retrieve            formulate (try again)
```

What each node does:
- retrieve: pulls the rules and the closest facts from the KB (BM25 keyword search). The first time it grabs 6 facts. If it has to retrieve again it grabs 12 and adds what the judge said was missing to the search.
- judge: Gemini looks at the context and says if it's enough to answer the question. If not, it says what's missing and the graph goes back to retrieve (only one extra time).
- formulate: Gemini thinks step by step about which rule answers the question (chain of thought), then writes the Prolog goal.
- check: makes sure the goal uses a real predicate, has the right number of arguments, and has no variables. If not, the error goes back to formulate (up to 3 tries).
- reason: my backward chainer from Task 7 proves the goal and gives the trace.

Files:
- logic_graph.py is the main program
- retriever.py is the RAG retriever
- backward.py is my backward chainer from Task 7
- kb.pl is the KB (20 facts, 5 rules)
- questions.json has 10 test questions with the right answers
- results.json is the output from my run

To run it:

```
pip install langgraph langchain-core langchain-google-genai rank_bm25
export GEMINI_API_KEY=your_key_here
python3 logic_graph.py
python3 logic_graph.py --question "Can Maya take CSE 12?"
python3 logic_graph.py --draw
```

--draw prints the graph as a mermaid diagram. `--mock` runs it without an API key. In the mock, Q3 gives a bad predicate first to test the retry, and Q7 and Q10 have the judge say the context isn't enough to test the extra retrieval.

Example of the judge sending it back for more facts:

```
Q10: Can Maya take CSE 101?
  path: retrieve -> judge -> retrieve -> judge -> formulate -> check -> reason
  judge said context wasn't enough (...), so it retrieved again
  goal: can_take(maya, cse101)
  answer: false
    could not prove can_take(maya, cse101)
      rule failed at: not missing_prereq(maya, cse101, _)
```
