export function formatProjectNumber(zeroBasedIndex: number): string {
  return String(zeroBasedIndex + 1).padStart(3, "0");
}
