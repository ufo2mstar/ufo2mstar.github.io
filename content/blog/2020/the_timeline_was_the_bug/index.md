+++
date = '2020-11-19'
title = 'The Timeline Was the Bug'
categories = ['Thoughts']
tags = ['Design', 'Program Management', 'Notifications', 'Engineering']
summary = 'A text opt-in looked like a notifications tweak. It was a path from checkout to the message a customer can reply STOP to. Sketch of splitting the work, pulling in the team that had already touched checkout, and shipping a reusable pipe instead of a one-off.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): a checkout opt-in for shipment texts may identify your employer. Keep, genericize, or hold? -->

Sketch only. Draft. This repo is public even while `draft = true`. No executive names, contact-rate numbers, or internal service names unless you later decide a specific figure is publishable.

Date is a placeholder. This wants to sit after the peak it was aimed at, not during the scramble.

# It was not a notifications project

The ask: let a customer opt in, at checkout, to shipment texts. Especially for orders that take long enough to generate "where is my stuff?"

The first scope read as template plus trigger. The real scope was the retail path. Checkout, subscription registry, the system that is allowed to talk to the customer, the notification rules, the post-order updates. Teams in the middle of their own migrations do not want an away-team on the critical path. They are right to resist.

TODO(naren): the moment you knew the Q4 date was fiction. What you said, and to whom, in one paragraph. The useful sentence is the trade, not the bravery.

# Split on the order, not on the org chart

Pre-order and post-order can move at the same time if the contract between them is explicit. That split was the schedule. More people only help after the cut is real.

The other move: find the team that had already put a similar control on a checkout page, and make their involvement the plan instead of a courtesy review.

TODO(naren): what you gave up to get that team. What you refused to parallelize because the data path was still one path.

# Consensus is a diagram

Resistance dropped when scenarios, edge cases, and the data path were boring enough to argue with. Where it was not an engineering decision, product and skip-levels had to pick a future. That is not escalation theater. It is refusing to let an engineer invent a policy.

Keep the design point, cut the meeting list:

- A new feature on a platform is a pipe later teams can use, or it is a branch everyone will fear.
- Unexpected limits during implementation are the design, continuing. Say which limit changed the shape.
- Simple meant one opt-in that reached the sender, not a workflow engine.

# The number, if you can publish it

There is an adoption figure and an opt-out figure in the notes. They are the ending, not the lede. Leave them out until you know they are yours to share. The qualitative version still works: almost everyone who saw the choice took it, and almost nobody immediately reversed it. That is a product result, not a launch metric.

TODO(naren): confirm what you can say. Then one sentence on what you would measure differently next time.

Sibling sketches: [Proactive Beats a Contact](/blog/2020/06/18/proactive_beats_a_contact/), [Stop Filtering, Start Tagging](/blog/2021/05/12/stop_filtering_start_tagging/).
