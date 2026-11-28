+++
date = '2022-03-17'
title = 'Self-Service Beats a Spreadsheet'
categories = ['Thoughts']
tags = ['Product', 'Notifications', 'Migrations', 'Engineering']
summary = 'Subscription config that only an engineer can edit does not scale past the first channel. Sketch of a no-downtime migration and the page that made the next channel boring.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): operator subscriptions by site and business line, then a chat channel, may identify your employer. Keep, genericize, or hold? -->

Sketch only. Draft. Edited from the phone. This repo is public even while `draft = true`. No internal app names, table schemas, or room links.

Date is a placeholder.

# The config was the product

Operators could subscribe to exceptions: which kind, which site, which line of business. The storage was real. The editing path was not. Every change was a person who knew the shape of the records.

That fails twice. It does not survive a second channel (mail, then chat). And it makes the engineer the queue.

TODO(naren): how a change actually happened before. Who filed what, what you were afraid to edit live, how often it was wrong.

# Migrate first, UI second

The interesting work was not the form. It was moving existing subscriptions onto a shape that could grow, with nobody noticing an outage. Doing that alone is a fact. It is not the moral. The moral is: a self-service page on top of a fragile table is a nicer way to cause an incident.

TODO(naren): the migration invariant. What had to stay true mid-write. How you proved it. Cut any step that is only interesting because of an internal tool name.

# Then abstract the worker

One process that did every notification on an exception update was not going to grow a channel. Workers per notification path, triggered by the update, was the recommendation. Other people built it. Say that. Ownership of the idea is enough. Do not narrate their project.

The chat-room channel is the proof the model held, not a feature announcement.

# UI is not a coat of paint

Same year, same surface: the app had to be usable by more than one business line. Organizing the front-end so a new page was a page, and using the design system you already had, was part of making self-service believable. If this bloats, point at the tagging post and keep only the sentence: operators will not use a correct system that feels like a different product per team.

Earlier: [Stop Filtering, Start Tagging](/blog/2021/05/12/stop_filtering_start_tagging/). Next constraint, different post: [Reuse the Lock](/blog/2022/06/09/reuse_the_lock/).
