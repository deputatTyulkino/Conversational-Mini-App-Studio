const DAY_MS = 86_400_000;

export function dayNumber(iso: string) {
  return Date.parse(iso + "T00:00:00Z") / DAY_MS;
}

export function isoDay(day: number) {
  const bounded = Math.max(
    dayNumber("0001-01-01"),
    Math.min(dayNumber("9999-12-31"), day),
  );
  return new Date(bounded * DAY_MS).toISOString().slice(0, 10);
}

export function formatDay(iso: string) {
  return iso.split("-").reverse().join(".");
}
