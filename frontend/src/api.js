// Send data to the Python server. On failure, throw an Error with a message for the user.
async function post(path, data) {
  let response;
  try {
    response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
  } catch {
    throw new Error("We can't reach the server. Check your internet and try again.");
  }

  const body = await response.json().catch(() => null);
  if (!response.ok || body === null) {
    throw new Error(body?.detail ?? "Something went wrong on our side. Please try again.");
  }
  return body;
}

export const readSms = (sms) => post("/api/analyze", { sms });
export const getAnswer = (details) => post("/api/answer", details);
