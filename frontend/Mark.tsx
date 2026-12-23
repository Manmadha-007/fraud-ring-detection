export function Mark({ plain = false }: { plain?: boolean }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true">
      {!plain && <rect width="48" height="48" fill="#55f58a" rx="13" />}
      <path
        d="M2 15Q2 3 14 3H35L26 12H15Q11 12 11 16V30L2 39ZM15 19L24 10V32Q24 36 28 36H35Q38 36 38 32V18L47 9V33Q47 45 35 45H27Q15 45 15 33ZM28 16L37 7V25L28 34Z"
        transform={plain ? undefined : "translate(6 6)scale(.75)"}
        fill={plain ? "currentColor" : "black"}
      />
    </svg>
  );
}
