# Task 5 - Logic-LM

This is my version of Logic-LM (Pan et al., 2023) using Gemini and SWI-Prolog. I tested it on my course KB from Task 4.

How it works:
- Gemini takes an English question and turns it into a Prolog query
- Prolog runs the query on courses.pl
- If Prolog gives an error, the error gets sent back to Gemini to fix (up to 3 tries)
- The answer is either yes/no or a list

I also had Gemini answer the same questions by itself with no Prolog so I could compare the two.

Files:
- logic_lm.py runs everything and prints the accuracy
- prolog_engine.py connects Python to Prolog
- courses.pl is my KB from Task 4 with one fix (explained below)
- questions.json has the 10 test questions and the right query for each one
- results.json is the output from my run

To run it:

```
pip install google-genai janus-swi
export GEMINI_API_KEY=your_key_here
python3 logic_lm.py
```

You can also run `python3 logic_lm.py --mock` to test it without an API key.

My results: Logic-LM got 10/10 and Gemini by itself got 8/10.

One bug I found: asking `can_take(S, cse101)` gave back a random variable instead of krish. This happens because `\+` doesn't work right if the variable doesn't have a value yet. I fixed it by adding `student(S)` at the start of the can_take rule so S gets a value first.
