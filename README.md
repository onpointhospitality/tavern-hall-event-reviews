# Tavern Hall event reviews

The event reviews shown at https://www.tavern-hall.com/event-feedback.

- `reviews.json`: every review, newest first. Each one is date, score, comment, event type, repeat guest.
- `processed.json`: survey entries already handled, so nothing posts twice.
- `add_reviews.py`: adds new surveys and refuses to save if a review was changed, dropped or still has contact details.

We post every answer, good and bad, in the host's own words. We only take out private details: guest names, company names and contact information.

Everything in this repository is public. Never add guest names, emails, phone numbers or original survey exports.
