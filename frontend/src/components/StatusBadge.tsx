const LABELS: Record<string, string> = {
  created: "Starting",
  auditing: "Auditing",
  verifying: "Verifying",
  drafting: "Drafting",
  awaiting_clarification: "Needs your input",
  awaiting_approval: "Awaiting approval",
  completed: "Completed",
  dispute_declined: "Declined",
  halted_budget: "Budget halted",
  failed: "Failed",
};

export function StatusBadge({ status }: { status: string }) {
  return <span className={`status-badge status-${status}`}>{LABELS[status] ?? status}</span>;
}
