+++
date = '2021-09-23'
title = 'The Scale-Up Tax'
categories = ['Thoughts']
tags = ['Performance', 'Cost', 'Architecture', 'Engineering']
summary = 'Multi-tenant meant more events, not more heroics. Sketch of async boundaries, rule tweaks, and a cost cut that only showed up after the design stopped assuming one business line.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): stand alone, or fold this into Stop Filtering, Start Tagging? -->

Sketch only. Draft. This repo is public even while `draft = true`. No account ids, dashboard links, or internal service names.

Date is a placeholder. Fold this into [Stop Filtering, Start Tagging](/blog/2021/05/12/stop_filtering_start_tagging/) if it cannot stand without repeating that post.

# More tenants is a load test you scheduled

Once ingestion is not a single filter, TPS stops being a future problem. The design move was to split work onto async processors and keep the hot path from doing joins, fan-out, and notification in one invocation.

TODO(naren): the failure mode that forced the split. A lambda doing too much? A stream that amplified writes? A rule evaluated per event that should have been evaluated per group? Pick one and tell it properly.

# Rules are code with worse reviews

There was a rules layer in the path. Tweaking it was not "config." It was behavior, and it needed the same suspicion as a branch you cannot step through.

TODO(naren): one rule change that looked local and was not. What you measured after.

# The 40 to 50 percent

The notes claim a large cut in projected cost after scale-up, from code and config tuning, not from a discount conversation. Do not publish the number until you can show the before/after without internal screenshots. The public version can be: the design's cost only became visible once we priced the multi-tenant volume, and a lot of it was waste we had been calling headroom.
<!-- TODO(Naren): the notes claim a 40 to 50 percent cost cut. Confirm you can publish that number? -->

Likely contents, each a short section or a cut:

- Default and shared infrastructure over bespoke always-on.
- Fan-out shape. One update should not wake every subscriber path.
- Caches and batching you can justify, not caches you added because latency felt bad.
- Formatting, pipeline auto-approvals, local defaults. Mention only if you can tie them to fewer bad releases. Otherwise they are a different, smaller post about dev loop.

# Delete this post if

You cannot tell the cost story without the multi-tenant story, and you do not have a number or a shape you are willing to show. A merged section in the tagging post is a better outcome than two thin ones.

Related, already drafted, do not repeat: [Metrics Should Answer Questions](/blog/2024/04/17/metrics_should_answer_questions/).
