+++
title = 'Publish'
date = '2026-10-07'
draft = true
showDate = false
showReadingTime = false
showPagination = false
showWordCount = false
showAuthor = false
showTableOfContents = false
summary = 'This laptop only. Commit the files saved from the phone, then publish. The live site updates when the deploy is green.'
+++

The phone can edit a draft. It cannot publish. This page is that step, and it only runs on this laptop.

Save writes the markdown file here. Commit chooses which of those files to keep. Publish runs `make check`, then sends `main` to GitHub. When the deploy is green, the live site has that commit.

<div id="publish-root"></div>
