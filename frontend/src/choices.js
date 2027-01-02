// The keys match backend/options.py in the Python code.
export const PROBLEMS = [
  { key: "P2P_NOT_CREDITED", label: "My friend didn't get the money" },
  { key: "P2M_NOT_CONFIRMED", label: "The shop didn't get the payment" },
  { key: "FRAUD", label: "I didn't make this payment" },
  { key: "BANK_NOT_RESPONDING", label: "My complaint was ignored" },
];

export const BANK_TYPES = [
  { key: "COMMERCIAL", label: "Commercial (SBI, HDFC, ICICI…)" },
  { key: "SMALL_FINANCE", label: "Small finance bank" },
  { key: "PAYMENTS", label: "Payments bank" },
  { key: "LOCAL_AREA", label: "Local area bank" },
  { key: "RRB", label: "Regional rural bank" },
  { key: "UCB", label: "Urban co-operative bank" },
  { key: "RCB", label: "Rural co-operative bank" },
];

export function isFailedPayment(problem) {
  return problem === "P2P_NOT_CREDITED" || problem === "P2M_NOT_CONFIRMED";
}
