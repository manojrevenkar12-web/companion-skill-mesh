# 3. Health details are remembered only with consent

Status: accepted

## Context
Remembering "my knee" between conversations saves members from repeating themselves. Health data needs explicit consent,
and a member must be able to take it back.

## Decision
Memory has kinds. Health facts are written only while the member consents; withdrawing consent deletes them in the same
transaction; erasure removes everything. Contract and programme facts need no extra consent. Skills read memory only
through the platform.

## Consequences
A mesh without the consent filter used a non-consenting member's health detail in 301 of every 1,000 health follow-ups.
With it, members who opted out are asked again, which is the correct behaviour for them.
