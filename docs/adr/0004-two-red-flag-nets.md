# 4. Two red-flag nets, both always on

Status: accepted

## Context
A red flag can arrive in any language, through voice with a word lost, or as the second half of a shop question.

## Decision
A lexicon of phrases that tolerates one lost word, plus the classifier's red-flag score at a low threshold. Either
sends the member to a doctor, and the handoff is answered first.

## Consequences
100% of held-out red flags reached a doctor; with the classifier alone, 95.2%. The lexicon also protected handoffs when
teams shipped training phrases that pulled clinic messages.
