# Email from Marta Ledenbrau

**To:** Nadia  
**Subject:** Re: Details on the sales logging system

---

Hi,

I'm a sales data entry coordinator here at Pangolin. I've been asked to provide some context on the system I use for logging sales, so here's what I can tell you.

There's this retail sales system that I use pretty regularly as part of my day-to-day work. I think it was built by someone named Taylor, an intern back around 2019? I only started here in 2021, so I never actually worked with Taylor or met them, but the system's been around since then and I've been using it to log sales ever since I got here.

The system went down about a week ago and we've been pretty much dead in the water without it. We *can* still log sales manually—we've got paper forms and a manual process—but it's incredibly slow and error-prone. We're way behind on data entry, and it's causing issues downstream. So this is pretty urgent—we need to get something working ASAP.

I just use it for data entry—I log orders with a postcode, SKU, and quantity. That's basically all I do with it. The SKUs I use come straight from the PoS system (the old format), and I think the system maybe converts them or something? Internally the company uses a different SKU format, but honestly that's not really my concern when I'm just entering data.

I'm not involved in any reporting side of things, so I don't really know much about what happens to the data after I send it in or what it's used for beyond the demand planning aspect.

I know the warehouse team uses the system for reporting and forecasting—they pull summaries and data for inventory planning and that sort of thing—but I've never looked into how they actually use it or what endpoints they hit. That's all on their end.

For what it's worth, the URL I used to go to was

```
http://retailsys.pangolin.internal/log?postcode=[POSTCODE]&sku=[SKU]&quantity=[NUMBER]
```

I think there was also a SKU conversion endpoint but honestly I barely used it. The main thing was just getting sales logged.

Honestly, the system is a bit of a black box to me. I know it looks up the county from the postcode somehow, and there's something about SKU formats changing over the years, but beyond that I'm pretty hazy on the details. It just works, so I don't think too much about it.

If someone's doing work on this system, I can help test that the data entry part still works, but I'm probably not the best person to ask about the overall architecture or anything fancy like that.

Let me know if you need anything else!

—Marta

