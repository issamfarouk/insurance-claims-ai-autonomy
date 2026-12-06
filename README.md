# AI autonomy in insurance claims

How much should an AI decide on its own, and where must a person stay in charge? This project answers that question for one everyday business process: car insurance claims.

## The problem

EuroSecure, a fictional mid-sized German car insurer, handles about 30,000 claims a year on paper and email. Each claim takes about 45 minutes of work, and customers wait days for a simple payout and weeks for a complex one. An AI could make this much faster. But if it decides everything alone, fraud and wrong payouts slip through and the law is broken. If it decides nothing, nothing gets faster.

## The goal

A claims process that is fast where it can be and careful where it must be:

- simple claims are decided in under an hour, clear glass damage in under 15 minutes
- losses from wrong decisions do not grow
- the company's rules hold: two people approve any payout above €10,000, a compliance unit joins from €50,000, every denial has a documented reason, and a person can always explain a case

## The approach

1. For every step of the process, decide how much the machine may do on its own, using a published scale of [twelve levels of automation](https://doi.org/10.1007/978-3-032-13426-4_9).
2. Model the whole process in BPMN 2.0, with the chosen level on every step.
3. Justify every choice: why not more autonomy, and why not less.
4. Generate the model from Python code, so anyone can rebuild and change it.
