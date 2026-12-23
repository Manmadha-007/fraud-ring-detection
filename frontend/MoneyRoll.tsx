import { useState } from "react";

// Keep the previous transfer above the keyed account buttons, which remount on each leg.
export function useMoneyRoll(amount: string) {
  const [pair, setPair] = useState({ current: amount, previous: amount });
  if (pair.current !== amount) {
    setPair({ current: amount, previous: pair.current });
  }
  const old = pair.previous;
  const increasing = Number(amount.slice(1)) > Number(old.slice(1));
  const width = Math.max(amount.length, old.length);

  return (
    <strong className="moneyRoll" key={amount} aria-label={amount}>
      <i className="reels" data-rise={increasing} aria-hidden="true">
        {Array.from({ length: width }, (_, index) => {
          const digit = amount[index] ?? "";
          const before = old[index] ?? "";
          return (
            <i
              key={index}
              className="reel"
              data-before={before !== digit ? before : undefined}
              style={{ animationDelay: Math.max(0, index - 1) * 22 + "ms" }}
            >
              <i>{digit}</i>
            </i>
          );
        })}
      </i>
    </strong>
  );
}
