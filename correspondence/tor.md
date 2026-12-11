# Email from Tor Andersen

**To:** Nadia  
**Subject:** Re: Context needed on the reporting system

---

Hi,

I'm in the logistics and inventory planning team. I work with data from the retail system to create forecasts and reports for our warehouse operations. I pull monthly, quarterly, and yearly reports to track demand trends and plan our inventory. Here's what I can tell you:

The system's always been a bit temperamental, so I've gotten used to hitting the database directly when the API gets flaky. There's a `sale` table with the raw sales data and a `county` table with county IDs, names, and codes.

It's actually supposed to do all the forecasting for me. That was the promise initially, but it's never been able to do that. I get what data I can out, and then do a lot of manual editing/refining.

Right now I can't access the database at all, so I can't pull any data. The whole database is gone, I think. Wiped when the server failed.

The reporting endpoints are:

```
http://retailsys.pangolin.internal/report?month=[MONTH]&year=[YEAR]
http://retailsys.pangolin.internal/report?quarter=[QUARTER]&year=[YEAR]
http://retailsys.pangolin.internal/report?year=[YEAR]
```

Don't know much beyond that—the architecture, SKU conversion, how Marta logs stuff, none of it. Just need the reports working.

When it went down, we had no way to pull current numbers. Broke our logistics planning.

Happy to test the rebuild if you need it.

—Tor
