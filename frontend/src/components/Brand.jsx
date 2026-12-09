export default function Brand({ size = 20 }) {
  return (
    <span className="brand-mark">
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <rect x="1" y="1" width="22" height="22" rx="6" fill="currentColor" />
        <path
          d="M7 12.5L10.5 16L17 8.5"
          stroke="var(--color-surface)"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <span>DocVerify</span>
    </span>
  );
}
