# Money and feedback

## Record an expense or income

Create a **Currency transaction** with workshop, date, description, currency and amount. Use a
negative amount for an expense and a positive amount for income. Add category, account,
merchant, order reference, URL or notes as needed.

Optionally link a project, equipment or material lot in the same workshop. A lot accepts one
transaction with a nonpositive amount; the whole amount is used as its purchase cost for
[blueprint estimates](blueprints.md#estimate-material-cost). Financial transactions do not move
stock. An activity can also link to a transaction in its workshop.

The dashboard shows expense totals as positive amounts by currency for the last week, current
quarter and year to date. Income is excluded. The report uses transaction dates in UTC and does
not convert currencies.

## Add feedback and files

Add feedback on a project or activity form, or create a **Feedback** record for exactly one of
them. After saving, use **Manage media** to attach files. Admin records the current user as the
user who recorded new feedback.

Files use the host project's configured storage. File content types are identified from
signatures; this is not a security check. Configure storage, upload limits and access controls
in the host project.
