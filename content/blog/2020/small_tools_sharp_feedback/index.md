+++
date = '2020-09-16'
title = 'Small Tools, Sharp Feedback'
categories = ['Thoughts']
tags = ['Testing', 'Tools', 'Developer Experience']
summary = 'Two small tools from the same itch: snapshot tests for notification templates, and a place to host tiny scripts without a project. Sketch. Split this if either half wants to be its own post.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): keep the template-testing and script-host halves in one post, or split them? -->

Sketch only. Draft. This repo is public even while `draft = true`. No internal links, ticket ids, or tool codenames you would not say on a stage.

Date is a placeholder.

Split test: if the template-testing half runs long, cut the script host into its own draft. They share a motive, not a design.

# The gap was feedback, not coverage

Notification templates are code that nobody treats as code. A wording change ships because someone eyeballed a render. The next person cannot tell which fixture was supposed to prove the date format.

I wanted Jest-style snapshots for a template language that had no such thing. Write the fixture, render, diff. The test should say what it intends. Maintenance should be "update the snapshot," not "rewrite the assertion archaeology."

TODO(naren): a before/after. How long a template change took, and what the diff showed that eyeballing missed. Public tech names only (Freemarker is fine if you want it; the internal template product name is not required).

Keep:

- Fast feedback is the feature.
- A library, not a service. No one should file a ticket to test a template.
- Snapshot tests lie if the fixture is fantasy data. Say what fixture discipline you actually used.

# A CMS for scripts you would otherwise paste

The second tool was a place to put small scripts: store, share, run. Not a platform. A low door.

Use cases worth one paragraph each, or cut to one:

- Text munging you do twice a week.
- A cleanup step before a real pipeline.
- An API demo that should not become a repository.

TODO(naren): did anyone else use it? If the answer is "mostly me," the post is about the instinct, not the product. That is still a post. Do not inflate it.

# What they have in common

Both came from refusing a recurring tax. Both were done beside the main project, which is why they stayed small enough to finish.

Do not write this as an innovation-fair recap. Write it as: the main project was notifications, and the missing tools were how we knew the templates were right and how we stopped re-solving ten-line problems.

Sibling sketches: [Proactive Beats a Contact](/blog/2020/06/18/proactive_beats_a_contact/), [The Timeline Was the Bug](/blog/2020/11/19/the_timeline_was_the_bug/).
