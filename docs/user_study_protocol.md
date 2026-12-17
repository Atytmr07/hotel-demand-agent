# Pilot user study protocol (B6) - not yet run

Goal: check whether people can get the five kinds of answers from the agent without help. 3-5 participants (students or staff in industrial engineering or hospitality).

Consent: read the short statement aloud and record only that verbal consent was given. Collect no names, emails or demographics; participants get ids P1, P2, ...

Tasks (one question each, in this order; the participant types the question, the facilitator does not suggest wording):
1. Find the expected occupancy of the City hotel over the next four weeks.
2. Ask for booking limits for the Resort hotel if walking a guest costs 3 times the room price.
3. Find out whether the optimization beats the simple rule at the City hotel.
4. Find out how the result depends on the walk cost at the Resort hotel.
5. Find out what the system assumes about capacity.

Measures per task: completed (1/0; the answer contains the requested quantity), time to a usable answer (s), number of reformulations, help needed (1/0). After the tasks: trust in the numbers (1-5), clarity of assumptions (1-5), one free comment.

Record in `data/user_study_results.csv` (template: `data/user_study_template.csv`); summarise with `python -m hotel_agent.user_study`.
With 3-5 participants report counts and ranges only; no significance tests.
