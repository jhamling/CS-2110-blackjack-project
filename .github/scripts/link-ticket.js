// Links a pull request to its ticket issue using the branch name.
//
// Branch "BJ-20" -> finds the issue titled "BJ-20 ..." (e.g. #31) -> adds "Closes #31" to the PR
// description and links the two through the API. GitHub then shows the PR under the issue's Development section and on the Project
// board, and closes the issue when the PR merges.
//
// Branches that aren't named BJ-<number> are ignored. If a ticket ID matches no issue, or more than
// one open issue, it leaves one comment on the PR instead of guessing.
//
// Called by .github/workflows/link-ticket.yml through actions/github-script.

const MARKER = "<!-- link-ticket -->";   // tags the bot's own comments so it never repeats one

function ticketNumber(text) {
  // "BJ-07", "bj-7", "BJ-07-hand-class" -> 7 ; anything else -> null
  const match = /^BJ-(\d+)(?:\b|-|$)/i.exec(text || "");
  return match ? Number(match[1]) : null;
}

function alreadyLinked(body, issueNumber) {
  // True if the description already has e.g. "Closes #31" / "fixes #31" / "Resolved #31"
  const pattern = new RegExp(`\\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\\s+#${issueNumber}\\b`, "i");
  return pattern.test(body || "");
}

async function commentOnce(github, owner, repo, prNumber, message) {
  const comments = await github.paginate(github.rest.issues.listComments,
    { owner, repo, issue_number: prNumber, per_page: 100 });
  if (comments.some(c => (c.body || "").includes(MARKER))) return false;
  await github.rest.issues.createComment({ owner, repo, issue_number: prNumber, body: `${MARKER}\n${message}` });
  return true;
}

async function linkTicket({ github, context, core }) {
  const pr = context.payload.pull_request;
  const { owner, repo } = context.repo;
  const ticket = ticketNumber(pr.head.ref);
  if (ticket === null) {
    core.info(`Branch "${pr.head.ref}" isn't named BJ-<number>; nothing to link.`);
    return { action: "ignored" };
  }
  const id = `BJ-${String(ticket).padStart(2, "0")}`;

  const issues = (await github.paginate(github.rest.issues.listForRepo,
    { owner, repo, state: "all", per_page: 100 }))
    .filter(issue => !issue.pull_request && ticketNumber(issue.title) === ticket);
  const open = issues.filter(issue => issue.state === "open");
  const candidates = issues.length === 1 ? issues : open;

  if (candidates.length !== 1) {
    const found = issues.map(i => `#${i.number} (${i.state})`).join(", ") || "none";
    const message = issues.length === 0
      ? `Couldn't find an issue titled "${id} ..." for branch \`${pr.head.ref}\`, so this PR isn't linked to a ticket.`
      : `Branch \`${pr.head.ref}\` matches more than one ${id} issue (${found}), so this PR wasn't linked automatically. ` +
        `Add "Closes #<number>" to the description, or rename the duplicate ticket.`;
    await commentOnce(github, owner, repo, pr.number, message);
    core.warning(message);
    return { action: "commented", issues: issues.map(i => i.number) };
  }

  const issue = candidates[0];
  if (!alreadyLinked(pr.body, issue.number)) {
    const body = `${(pr.body || "").trimEnd()}\n\nCloses #${issue.number}`.trimStart();
    await github.rest.pulls.update({ owner, repo, pull_number: pr.number, body });
  }
  // GitHub doesn't register "Closes #N" when the Actions bot writes it, so link the two directly
  // as well. Doing it again when they're already linked is harmless.
  await github.graphql(
    `mutation($issue: ID!, $pr: ID!) {
       addCloseIssueReferences(input: { issueId: $issue, pullRequestIds: [$pr] }) { clientMutationId }
     }`,
    { issue: issue.node_id, pr: pr.node_id });
  core.info(`Linked PR #${pr.number} to #${issue.number} (${issue.title}).`);
  return { action: "linked", issue: issue.number };
}

module.exports = linkTicket;
module.exports.ticketNumber = ticketNumber;
module.exports.alreadyLinked = alreadyLinked;
