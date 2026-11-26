import { cn } from "@opal/utils";
import type { IconProps } from "@opal/types";

// WebRouter mark (a router with two antennas). The mark is monochrome, so it
// is rendered in the current text color to stay visible in light and dark
// themes.
const SvgWebRouter = ({ size, className, ...props }: IconProps) => (
  <svg
    width={size}
    height={size}
    viewBox="-2 -15 35 35"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={cn(className)}
    {...props}
  >
    <title>WebRouter</title>
    <g fill="currentColor">
      <rect
        x="6"
        y="-13"
        width="3"
        height="14"
        rx="1.5"
        transform="rotate(-10 7.5 -6)"
      />
      <rect
        x="22"
        y="-13"
        width="3"
        height="14"
        rx="1.5"
        transform="rotate(10 23.5 -6)"
      />
      <rect
        x="1"
        y="1"
        width="29"
        height="17"
        rx="1"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      />
      <path d="M8 9h2v3H8z M15 9h2v3h-2z M22 9h2v3h-2z" />
    </g>
  </svg>
);

export default SvgWebRouter;
