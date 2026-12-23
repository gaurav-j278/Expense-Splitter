function csvCell(value) {
  const str = String(value ?? "");
  return /[",\n]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str;
}

function toRupees(paise) {
  return (paise / 100).toFixed(2);
}

export function exportGroupCsv({
  group,
  members,
  expenses,
  settlements,
  balances,
  suggestedSettlements,
}) {
  const rows = [];
  rows.push(["Title", "Amount (INR)", "By", "Date", ...members.map((m) => m.name)]);

  // Expenses & settlements in chronological order
  const timeline = [
    ...expenses.map((e) => ({ type: "expense", date: e.created_at || "", data: e })),
    ...settlements.map((s) => ({ type: "settlement", date: s.created_at || "", data: s })),
  ].sort((a, b) => a.date.localeCompare(b.date));

  for (const item of timeline) {
    if (item.type === "expense") {
      const exp = item.data;
      const splitMap = Object.fromEntries(exp.splits.map((s) => [s.user_id, s.amount_paise]));
      const memberCols = members.map((m) => {
        const net = (m.id === exp.paid_by ? exp.amount_paise : 0) - (splitMap[m.id] || 0);
        return net === 0 ? "" : toRupees(net);
      });
      rows.push([exp.description, toRupees(exp.amount_paise), exp.paid_by_name, exp.created_at, ...memberCols]);
    } else {
      const s = item.data;
      const memberCols = members.map((m) => {
        if (m.id === s.payer_id) return toRupees(s.amount_paise);
        if (m.id === s.payee_id) return toRupees(-s.amount_paise);
        return "";
      });
      rows.push(["Payment", toRupees(s.amount_paise), s.payer_name, s.created_at, ...memberCols]);
    }
  }

  // Net Balance row
  const balanceMap = Object.fromEntries(balances.map((b) => [b.user_id, b.net_paise]));
  rows.push(["Net Balance", "", "", "", ...members.map((m) => toRupees(balanceMap[m.id] || 0))]);

  // Suggested Payments section
  rows.push([]);
  rows.push(["Suggested Payments"]);
  for (const s of suggestedSettlements) {
    rows.push([s.from_name, "owes", s.to_name, toRupees(s.amount_paise)]);
  }

  // Trigger file download
  const csvContent = rows.map((row) => row.map(csvCell).join(",")).join("\n");
  const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `${group.name.replace(/\s+/g, "_")}_summary.csv`;
  link.click();
  URL.revokeObjectURL(link.href);
}