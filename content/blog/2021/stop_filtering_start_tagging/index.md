+++
date = '2021-05-12'
title = 'Stop Filtering, Start Tagging'
categories = ['Thoughts']
tags = ['Architecture', 'Multi-Tenancy', 'Design', 'Engineering']
summary = 'A logistics visibility tool built for one business line could not grow by accumulating filter lists. Sketch of tagging by tenant, joining only the subset you care about, and writing the current-state doc before the redesign.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): a multi-tenant logistics visibility tool for business lines may identify your employer. Keep, genericize, or hold? -->

Sketch only. Draft. This repo is public even while `draft = true`. No internal app names, wiki links, or partner-team names.

Date is a placeholder.

# Speed had a mortgage

The first version was tactical, for one line of business. Filters were hardcoded assumptions. That was the right trade when the question was "can operators see exceptions this month?" It was the wrong trade the moment a second business line wanted in.

The migration was not a config flag. Ingestion could not depend on those filters. Workflows had to take a new volume. Records needed a tenant. The UI had been deferred so long it was part of the architecture problem.

TODO(naren): one concrete filter list and the human process around it. Who added an id, how long it took, what broke when it was stale. Anonymous is fine.

# Tag, then subset, then join

The redesign idea, in one paragraph you should write slowly:

Stop maintaining custom filter lists with every dependency. Mark data with the business line. All later joins run on that subset. Async processors so the join survives the load that made the old path feel fast only because it was narrow.

TODO(naren): where this was subtle. Ordering? Late events? A record that belongs to two lines? If you hand-wave the async part, the post is a slogan.

# Write the system you inherited

A year of work by several engineers, outdated docs, a learning curve that blocked both new developers and the operations people the tool was for. The current-state writeup was not paperwork. It was how a redesign could be discussed without each meeting reconstructing history.

That may want to be the opening, not a footnote. A redesign you cannot explain to a non-author is not ready.

# What this post is not

Not the authz essay. Not the self-service notifications page. Those are 2022 sketches.

- [Reuse the Lock](/blog/2022/06/09/reuse_the_lock/)
- [Self-Service Beats a Spreadsheet](/blog/2022/03/17/self_service_beats_a_spreadsheet/)

The cost and runtime consequences of the wider pipe are the sibling: [The Scale-Up Tax](/blog/2021/09/23/the_scale_up_tax/).

Seed, a year earlier: [One Enriched Signal](/blog/2020/08/20/one_enriched_signal/).
