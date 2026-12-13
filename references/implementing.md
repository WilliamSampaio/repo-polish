# Implementing the plan

Only after the user asks. Confirm which tasks to apply if they did not say.

1. **Check access and state.** Confirm write access for each target repository. In a local folder, stop and ask if uncommitted changes touch the same files.
2. **Collect needed input.** Ask for everything in `needs_input` at once. Skip tasks that remain without an answer and say so.
3. **Branch.** Start from the analyzed branch and create a new one, such as `docs/polish-presentation`. Follow the repository's own contribution rules.
4. **Edit files.** Keep the project's voice, facts and structure. Preserve anchors that other pages may link to. Do not rewrite sections the plan does not mention.
5. **Verify every claim.** Check commands, versions, links and names against the repository. Run quick start commands only with permission, and say which ones were not run.
6. **Show the diff** before committing. Commit, push and open a pull request only if the user asked for it.
7. **Settings are public at once.** Show the current and new values, get confirmation for each, then apply:
   ```bash
   gh repo edit OWNER/REPO --description "..." --homepage "https://..." --add-topic one,two --remove-topic old
   ```
8. **Social preview.** There is no API. Tell the user to open Settings, General, Social preview.
9. **Run the collection again** on the new branch and report what changed, what is pending and why.

Never merge, publish a release, change the default branch or touch visibility as a side effect.
