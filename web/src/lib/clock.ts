// The server decides when a ticket runs out, so its clock counts and not the user's.

let ahead = 0;

export function noteServerTime(date: string | null): void {
  const time = date ? Date.parse(date) : NaN;
  if (!Number.isNaN(time)) ahead = time - Date.now();
}

export function msUntil(moment: string): number {
  return Date.parse(moment) - (Date.now() + ahead);
}
