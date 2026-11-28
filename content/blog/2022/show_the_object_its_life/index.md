+++
date = '2022-08-25'
title = 'Show the Object Its Life'
categories = ['Thoughts']
tags = ['GraphQL', 'Debugging', 'Data', 'Engineering']
summary = 'One query over a package, the truck, the load, and the exception beat four screens and a join in your head. Sketch of a demo that was really a debugging tool.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): a package, truck, load, and warehouse graph may identify your employer. Keep, genericize, or hold? -->

Sketch only. Draft. This repo is public even while `draft = true`. No internal demo links or leadership names.

Date is a placeholder. This was an innovation-week build. Do not write it as a hackathon post. Write it as a debugging post that happened to start as a demo.

# Plan versus what happened

A package has a life: planned movement, actual movement, the group it traveled with, the exceptions someone raised. That life lived in several hierarchies. Looking it up meant knowing which tool owned which id.

The tool was a single query. Ask for as much or as little as you need. The server already had the records. The missing piece was a schema that admitted they were one story.

TODO(naren): one debugging session where the graph view changed the conclusion. If you only have the demo reaction ("directors liked it"), this post is not ready. Park it.

# Why a flexible schema, not four endpoints

- Clients differ. An operator and a debugger do not want the same payload.
- One endpoint forces you to name the relationships once.
- Over-fetch is a choice the client makes, which is the point of this style of API. Say what you refused to let clients do.

Keep the implementation paragraph short. Storage you already had. A thin API. The win was the model.

# Interest is not a roadmap

Senior people liked it. The team could see it helping debug. Neither is a launch. The honest ending is what happened next: adopted, absorbed, or left as a demo. If it was left, the lesson is still real. Name the cost that kept it from becoming a page.

Thin companion, do not force into this post: hourly warehouse loads and a bad analytical-store incident. That is an ops story. It belongs with [Get to the Root Cause](/blog/2024/04/16/get_to_the_root_cause/) if anywhere.
<!-- TODO(Naren): this mentions a warehouse and analytical-store incident. Keep, move, or cut? -->

Sibling: [One Enriched Signal](/blog/2020/08/20/one_enriched_signal/).
