import styles from "./Tiffin.module.css";

type Props = { steam?: "none" | "still" | "rising"; lifting?: boolean; className?: string };

/** The steel tiffin. Its steam rises while Genie works, and its lid lifts once for an order. */
export function Tiffin({ steam = "none", lifting = false, className = "" }: Props) {
  return (
    <div className={`${styles.tiffin} ${lifting ? styles.lifting : styles[steam]} ${className}`} aria-hidden="true">
      <svg viewBox="0 0 160 188">
        <path className={styles.steam} pathLength="1" d="M80 38C54 14 104 -4 82 -28C62 -50 100 -66 88 -90C80 -106 58 -100 64 -84" />
        <path d="M22 100V66M138 100V66" stroke="#8E9A97" strokeWidth="5" strokeLinecap="round" />
        <path d="M28 72h104v30a5 5 0 0 1-5 5H33a5 5 0 0 1-5-5z" fill="#C3CBC8" />
        <path d="M28 111h104v30a5 5 0 0 1-5 5H33a5 5 0 0 1-5-5z" fill="#C3CBC8" />
        <path d="M28 150h104v30a8 8 0 0 1-8 8H36a8 8 0 0 1-8-8z" fill="#C3CBC8" />
        <path d="M40 72h15v35H40zM40 111h15v35H40zM40 150h15v38H40z" fill="#EEF1EE" />
        <path d="M60 72h4v35h-4zM60 111h4v35h-4zM60 150h4v38h-4z" fill="#DCE2DF" />
        <path d="M112 72h20v30a5 5 0 0 1-5 5h-15zM112 111h20v30a5 5 0 0 1-5 5h-15zM112 150h20v30a8 8 0 0 1-8 8h-12z" fill="#9BA7A3" />
        <path d="M25 70h110v5H25zM25 109h110v5H25zM25 148h110v5H25z" fill="#E4E9E6" />
        <path d="M25 75h110v1.500H25zM25 114h110v1.500H25zM25 153h110v1.500H25z" fill="#7F8C88" />
        <path d="M17 97h10v20H17zM133 97h10v20h-10zM17 136h10v20H17zM133 136h10v20h-10z" fill="#8E9A97" />
        <g className={styles.lid}>
          <path d="M28 66c1-13 22-20 52-20s51 7 52 20z" fill="#D2D9D6" />
          <path d="M42 66c1-9 7-14 18-17-6 5-8 10-8 17z" fill="#F3F5F2" />
          <path d="M108 49c14 3 23 9 24 17h-14c0-7-3-12-10-17z" fill="#A5B0AC" />
          <path d="M23 65h114v6H23z" fill="#E9EDEA" />
          <path d="M23 70h114v1.500H23z" fill="#7F8C88" />
          <path d="M68 46v-6a4 4 0 0 1 4-4h16a4 4 0 0 1 4 4v6" fill="none" stroke="#E3A81C" strokeWidth="5" />
        </g>
      </svg>
    </div>
  );
}
