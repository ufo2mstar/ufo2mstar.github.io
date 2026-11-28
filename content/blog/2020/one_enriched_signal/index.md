+++
date = '2020-08-20'
title = 'One Enriched Signal'
categories = ['Thoughts']
tags = ['Data', 'Architecture', 'Observability', 'Engineering']
summary = 'Downstream teams should not each reinvent the join. Sketch of an enrichment layer that collapsed several logistics signals into one message, and why that became the seed of a visibility tool.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): even without a company name, logistics enrichment and a visibility tool may identify your employer. Keep, genericize, or hold? -->

Sketch only. Draft. This repo is public even while `draft = true`. No internal links, ticket ids, system codenames, or coworker names.

Date is a placeholder.

# The missing join

Exception detection already existed. What it could not do was the boring, valuable thing: take several distinct signals and emit one combined message at the level a human or a downstream job actually cares about.

Without that, every consumer writes their own join, their own clock skew, their own "which id is the real id."

TODO(naren): name the signals in public language only (scan, promise, location, exception). One sentence on who was stuck doing the join by hand.

# I did not design the idea. I owned the path.

Someone else had the design. The work was infrastructure and the critical path: caches, queues, a general enrichment step that could call out without becoming a second product.

New-to-me pieces at the time: functions-as-glue, a typed client, auth between internal services, a half-migrated hosting platform. The lesson is not the vendor list. The lesson is taking a designed system across the line while the platform under it is moving.

TODO(naren): one thing that was harder than the design doc admitted. Queue duplication? Cache invalidation? Identity of the entity you join on?

# Shape, not features

Worth keeping if you write this up:

- Enrich at the edge of the pipeline, once.
- Process incoming signals through a queue. Do not do the join on the request that noticed the event.
- A cache is a product decision. Stale enrichment is a wrong page to an operator.
- "General purpose" is only real if the second consumer does not require a fork.

# What it turned into

This was not the visibility tool. It made the visibility tool obvious. Once you can join, you can filter, aggregate, and notify. That is a later post: [Stop Filtering, Start Tagging](/blog/2021/05/12/stop_filtering_start_tagging/).

The observability essays already on the site are the abstract version of this. Link them instead of repeating them.

- [Get to the Root Cause](/blog/2024/04/16/get_to_the_root_cause/)
- [Traces Consolidate the Story](/blog/2024/04/18/traces_consolidate_the_story/)

Sibling sketches: [Proactive Beats a Contact](/blog/2020/06/18/proactive_beats_a_contact/), [Small Tools, Sharp Feedback](/blog/2020/09/16/small_tools_sharp_feedback/).
