const arrows = {
  out: "M5 19L19 5M5 5H19V19",
  right: "M3 12H21M13 4L21 12L13 20",
  up: "M12 21V3M4 11L12 3L20 11",
  back: "M21 12H3M11 4L3 12L11 20",
};
export function Arrow({ direction }: { direction: keyof typeof arrows }) {
  return (
    <svg
      className="icon"
      width="20"
      height="20"
      data-flight={direction}
      viewBox="0 0 24 24"
      aria-hidden="true"
    >
      <path
        d={arrows[direction]}
        stroke="currentColor"
        strokeWidth="2.1"
        fill="none"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
