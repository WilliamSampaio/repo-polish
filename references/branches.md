# Branches and local folders

The facts may hold two views:

- `visitor_view`: the default branch on GitHub, which is what people see today.
- `requested_view`: the requested branch or the local folder.

Score `requested_view` when it exists, otherwise `visitor_view`. Always say which one was scored, and describe both when they differ.

| Default branch | Requested branch | Recommend |
|---|---|---|
| No README | Good README | Publish what already exists. Do not rewrite it |
| Older README | Better README | Show the main differences and suggest merging |
| README | No README, or a poorer one | Warn that merging may remove content |
| Same | Same | One analysis |

- If the default branch has no README, `branches_with_readme` lists branches that do. Tell the user, and analyze the most likely one as `requested_view`.
- Issue forms only work from the default branch.
- Description, topics, website, social preview and releases do not change with the branch. Do not count them as differences.
- In a local folder, warn about uncommitted changes or unpushed commits, because visitors cannot see them. `local.unpushed_commits` is null when the branch has no upstream.
- Never merge, or change the default branch, without an explicit request.
