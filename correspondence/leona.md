# Email from Leona Whitby

**From:** Leona Whitby (Director of Operations)  
**To:** Nadia  
**Date:** 2026-08-20  
**Subject:** Urgent: Retail system rebuild needed

---

Hi Nadia,

We're in crisis mode. The retail sales system went down about a week ago and we're still without it. The database (SQLite apparently?) was wiped when the server failed, so we've lost everything. Marta's team is backed up on paper doing manual data entry, and the warehouse team can't pull forecasting data. This is costing us real time and money.

I need you to rebuild this system properly. We've managed to recover the old source code, but we don't know if that's the actual version that was running or an earlier one, and besides, it's not production ready. I want this rebuilt the right way, not just patched up.

Here's what I need:

- Rewrite it in **Python**. I want maintainable code, not JavaScript
    - Good code as well; I've had a brief skim of the source, and while it's been a while since I was an actual coder, it's an absolute mess in there
- Use **PostgreSQL** for the database (we'll manage it properly this time--remote with backups, etc, but ig you can write the setup scripts/design the model with constraints and all, amazing)
- Environment variables for configuration and secrets; I want this to be easy to deploy and alter in the future
- **Minimum 60% test coverage**—I need confidence this won't break again
- Everything documented and runnable

The old code is a reference only. Don't copy its bad patterns. Look at it to understand what the system actually does, then write it properly.

I need:
- Working application with setup instructions
- Database schema and setup/seed scripts
- Test suite that proves it works
- A README explaining how to run it as a dev and work with it as a user
    - Pet peeve: please don't give me one of those overly-chatty AI ones here; short and sweet and specific
- Anything else you think would make the project more stable/sustainable/extensible/usable

This is critical. We need it back up ASAP, but focus on getting it right rather than getting it fast.

I've asked Marta to send over some context on how the system works from her end. I'll also have you talk to Tor from logistics—he knows the reporting side well enough.

Let me know if you need anything from me.

—Leona

