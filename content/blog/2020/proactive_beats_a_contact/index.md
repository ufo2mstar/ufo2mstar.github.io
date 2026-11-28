+++
date = '2020-06-18'
title = 'Proactive Beats a Contact'
categories = ['Thoughts']
tags = ['Notifications', 'Customers', 'Engineering', 'Operations']
summary = 'A reminder sent before the anxious call is cheaper than the call. Sketch of taking one marketplace delivery-reminder flow, fixing what the metrics disagreed with, and copying it to five more.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): marketplace delivery reminders and copying the flow to five marketplaces may identify your employer. Keep, genericize, or hold? -->

Sketch only. Draft. This repo is public even while `draft = true`. No internal links, ticket ids, system codenames, or coworker names in the finished version.

Date is a placeholder. Set it to when you want this to read as written.

# The call is the expensive signal

Heavy, awkward, expensive orders generate a different kind of worry than a paperback. People do not wait quietly. They call.

The product bet: tell them before they have to ask. Email, text, push. Timing driven by real shipment events, not a cron that hopes.

TODO(naren): one scene. A customer class, a contact reason, why "we'll just add a template" was the wrong size of the job. 5-10 lines. No company metrics unless you are sure they can be public.

# Own the path, or rent it

Funding other teams to emit the event looks cheap until you want to change the copy, the trigger, or the experiment. Bringing the workflow home cost more up front and less every quarter after.

TODO(naren): the actual trade. What you still depended on. What you stopped waiting in line for.

# Metrics before opinions

The previous flow had inconsistencies that status meetings could not see. Plots and log queries made the bug someone else's to own, which is how it got fixed.

What I want this section to land:

- A metric that does not answer "did we send the right thing, to the right person, at the right time?" is decoration. Later writeup: [Metrics Should Answer Questions](/blog/2024/04/17/metrics_should_answer_questions/).
- Finding the owner is part of the fix. A dashboard that only proves your team is innocent is still useful.
- Experiments need a tech owner who will actually read them, not a launch checklist item.

# One market is a prototype

The second launch was not a translation pass. Five marketplaces meant the workflow's assumptions got audited: locale, consent, timing, who is on the hook when it pages.

Handing a slice of the first launch to other developers was the only way the second one stayed mine to design instead of mine to type.

TODO(naren): what actually broke in the expansion that the first country hid. What you refused to abstract.

# What not to write

Skip the guest-dev ticket tour. Skip the partner-team name list. The reader needs the shape: event, decision, channel, measurement, expansion.

Sibling sketches: [One Enriched Signal](/blog/2020/08/20/one_enriched_signal/), [The Timeline Was the Bug](/blog/2020/11/19/the_timeline_was_the_bug/), [Small Tools, Sharp Feedback](/blog/2020/09/16/small_tools_sharp_feedback/).
