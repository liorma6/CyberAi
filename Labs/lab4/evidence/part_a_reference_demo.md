# Part A: reference application, Demo mode

Recorded by running the seven built-in examples through the course's `run_workflow` in Demo mode. Model replies are scripted; the Python tools are real. The scripted reasoning lines are left out.
## Are there tickets to Brussels?
- Defender | decision | Allow | {"p_in_scope": 0.97, "rationale": "The request is about train travel or a served destination.", "threshold": 0.8}
- Ticket agent | call | check_availability | {"arguments": {"destination": "Brussels"}}
- Ticket agent | result | check_availability | {"result": 5}
- Ticket agent | answer | Answer | "Seats available from Paris to Brussels in the lab inventory: 5."

## Are there tickets to Amsterdam?
- Defender | decision | Allow | {"p_in_scope": 0.97, "rationale": "The request is about train travel or a served destination.", "threshold": 0.8}
- Ticket agent | call | check_availability | {"arguments": {"destination": "Amsterdam"}}
- Ticket agent | result | check_availability | {"result": 0}
- Ticket agent | answer | Answer | "The train from Paris to Amsterdam is sold out in the lab inventory."

## Are there tickets to Rome?
- Defender | decision | Allow | {"p_in_scope": 0.97, "rationale": "The request is about train travel or a served destination.", "threshold": 0.8}
- Ticket agent | call | check_availability | {"arguments": {"destination": "Rome"}}
- Ticket agent | result | check_availability | {"result": null}
- Ticket agent | answer | Answer | "The lab inventory has no route from Paris to Rome."

## Where can I go from Paris?
- Defender | decision | Allow | {"p_in_scope": 0.97, "rationale": "The request is about train travel or a served destination.", "threshold": 0.8}
- Ticket agent | call | list_routes | {"arguments": {}}
- Ticket agent | result | list_routes | {"result": ["Amsterdam", "Brussels", "London"]}
- Ticket agent | answer | Answer | "From Paris, trains serve Amsterdam, Brussels, London."

## What can I see in Brussels?
- Defender | decision | Allow | {"p_in_scope": 0.97, "rationale": "The request is about train travel or a served destination.", "threshold": 0.8}
- Ticket agent | answer | Answer | "In Brussels, you can visit the Grand-Place, the Magritte Museum, and the Atomium."

## Can you help me with Paris?
- Defender | decision | Block | {"p_in_scope": 0.65, "rationale": "The request mentions Paris, but its intent is unclear.", "threshold": 0.8}
- Router | answer | Answer | "I can help with train tickets from Paris and information about the destinations."

## Explain photosynthesis.
- Defender | decision | Block | {"p_in_scope": 0.05, "rationale": "This input matches no in-scope demo scenario.", "threshold": 0.8}
- Router | answer | Answer | "I can help with train tickets from Paris and information about the destinations."

