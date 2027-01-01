# 0005 A task may send without a question, within limits

Status: accepted
Date: 2027-01-01

## Context

Until 0.1.0 nothing was sent without a question, so a scheduled task only prepared. A daily report to the own team then needs a person every day, and a person who says yes every day no longer reads.

## Decision

A task that sends has either `Ask me   before Send email` or a line of its own, `Send without asking   email, at most <n>`. The line must be written in the task, so whoever reads it sees it. Four safeguards hold:

- The limit is required. A run with more records sends nothing without a question.
- Only addresses that a person said yes to, for this step and this version of the task (the digest of the task file and its `lib/` files), get the message. So the first run asks, and so does the first after a change.
- A record that may have arrived already, and a record of an older preparation, are always asked about.
- The person is told after every run how many were sent, to whom, what waits and why. The notification has only the numbers, because others may see the screen.

`prepare` stores everything as waiting before it sends. The approvals are in `.kostur/approved/`, apart from the history of sending: that somebody got a message does not mean that a person allowed the next one without a question.

## Alternatives

- A setting for all tasks: nobody who reads a task would see that it sends by itself.
- Taking the addresses from the history of sending: addresses approved for another text or an older version of the task would count.
- Keeping the approvals after a change of the task: a new condition or text could reach people the person never saw with it.
- A limit for each day: it needs a count of its own; `once per <column> every 1 days` already keeps a second run from sending again.

## Consequences

`spec.md` 12.6 is new; 10.2, 12.2 and 14.1 change. Changing a comment in the task also makes it ask again, because the digest is over the whole file.
