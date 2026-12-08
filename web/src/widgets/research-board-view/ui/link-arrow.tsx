import {
  LINK_TONE_STYLES,
  type LinkTone,
} from "../../../entities/research-board/lib/link-tone";
import { cn } from "../../../shared/lib";

export function LinkArrow({ tone }: { tone: LinkTone }) {
  const { stroke, dashed } = LINK_TONE_STYLES[tone];
  const base = cn("fill-none stroke-2", stroke);

  return (
    <>
      <svg
        viewBox="0 0 16 24"
        className="ml-6 h-6 w-4 shrink-0 xl:hidden"
        aria-hidden
      >
        <path
          d="M8 24V4"
          className={base}
          strokeDasharray={dashed ? "4 3" : undefined}
        />
        <path
          d="M3 9l5-5 5 5"
          className={base}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <svg
        viewBox="0 0 28 16"
        className="mr-2 hidden h-4 w-7 shrink-0 xl:block"
        aria-hidden
      >
        <path
          d="M28 8H4"
          className={base}
          strokeDasharray={dashed ? "4 3" : undefined}
        />
        <path
          d="M9 3L4 8l5 5"
          className={base}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </>
  );
}
