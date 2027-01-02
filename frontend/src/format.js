// "2027-01-05" -> "5 January 2027". UTC stops the day from shifting with the time zone.
export function formatDate(isoDate) {
  return new Date(`${isoDate}T00:00:00Z`).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function formatRupees(amount) {
  return `₹${amount.toLocaleString("en-IN")}`;
}

// Today in India as "2027-01-05". The en-CA format is year-month-day.
export function today() {
  return new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
}
