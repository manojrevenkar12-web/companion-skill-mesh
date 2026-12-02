# 2. Amounts come from the rules tool and reach the member as cards

Status: accepted

## Context
Members ask what they will get back. A model that writes the amount gets it wrong a few percent of the time even with
the right tool output, and more in Dutch and Spanish.

## Decision
The country rules tool computes statutory share, plan top-up and what is left to pay; the skill returns them as a card.
An optional phrasing model may rewrite the sentence; if its rewrite changes any number, the draft is used. When the act
or the price is missing, the skill asks instead of guessing.

## Consequences
Wrong amounts per 1k coverage answers: 6.6 with cards, 29.9 when the model writes them, 122 for one agent. Applying
French rules everywhere would make almost every Belgian and Spanish amount wrong.
