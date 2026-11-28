+++
date = '2022-06-09'
title = 'Reuse the Lock'
categories = ['Thoughts']
tags = ['Security', 'Design', 'Product', 'Engineering']
summary = 'Fine-grained access control was the interesting build. The customers fit a coarse lock the company already ran. Sketch of how that argument got won.'
draft = true
+++
<!-- TODO(Naren): still a sketch with open holes. Fill the visible TODO scenes, merge it with a sibling, or keep it a draft? -->
<!-- TODO(Naren): the Sketch-only lines, placeholder date, and visible TODO(naren) notes will show if you publish this as-is. Move them into comments, fill them, or cut them? -->
<!-- TODO(Naren): several links point at other drafts that are not public yet. Ship this cluster together, or hold the links? -->
<!-- TODO(Naren): a coarse company-wide lock for exception access may still identify the workplace. Keep, genericize, or hold? -->

Sketch only. Draft. This repo is public even while `draft = true`. No internal security-team threads, bindle screenshots, or stakeholder names.
<!-- TODO(Naren): the disclaimer names bindle. Is that an internal tool to cut? -->

Date is a placeholder.

# The requirement was ambiguous because it was expensive

"Who can see this exception?" can mean a platform. It can also mean a question you have not asked the business yet. Off-the-shelf coarse access was declared unfit before anyone priced a real authorization service.

TODO(naren): the requirement in one sentence, as product said it, then as it looked after you talked to the people who would actually be locked out.

# Look for the existing answer before the elegant one

Other teams had versions of this. Some were too fine, some were theater. The useful work was a comparison: cost, who approves access, what you cannot express, what you do not need to express.

Security's boring recommendation won. Group membership plus the standard lock. Not a new policy engine.

The fine-grained cases that remained were design conversations with each business line, not a framework. Some of them were process. That is allowed.

# Consensus is a contrast, not a compromise essay

People were attached to the precise model because it sounded like safety. The way through was to show the precise model's cost and the coarse model's actual coverage of the users you had. Skip-level taste did not settle it. A table of options did, plus working sessions where partners could see their own people were included.

TODO(naren): one contentious point you changed your mind on. The promo notes say you did. The post is weaker if every turn is you being right.

# Architecture note, short

Say what you left in the design so a finer check could be added later without a rewrite. Then stop. This post is about not building the system. A plugin architecture tour would betray it.

If you want the slogan version: creating software was the wrong action. Make the post prove that with the rejected design, not with the slogan.

Pairs with [Self-Service Beats a Spreadsheet](/blog/2022/03/17/self_service_beats_a_spreadsheet/). A page that edits subscriptions without an access story is an incident.
