import { ShieldCheck } from "lucide-react";

export function GovEmblem({ className = "h-10 w-10" }) {
  return (
    <div
      className={`inline-flex items-center justify-center rounded-xl bg-gov-teal/15 text-gov-teal ring-1 ring-gov-teal/30 ${className}`}
      aria-hidden="true"
    >
      <ShieldCheck className="h-6 w-6" />
    </div>
  );
}

export function GovIllustration() {
  return (
    <svg
      viewBox="0 0 420 260"
      className="w-full max-w-md drop-shadow-sm"
      role="img"
      aria-label="Government digital citizen services illustration"
    >
      <defs>
        <linearGradient id="govCardGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#13315C" />
          <stop offset="100%" stopColor="#1D4E89" />
        </linearGradient>
        <linearGradient id="tealAccent" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#0D9488" />
          <stop offset="100%" stopColor="#14B8A6" />
        </linearGradient>
      </defs>

      {/* Outer backdrop */}
      <rect x="16" y="18" width="388" height="224" rx="18" fill="rgba(255,255,255,0.06)" stroke="rgba(255,255,255,0.14)" />

      {/* Civic building pediment */}
      <polygon points="210,36 130,72 290,72" fill="url(#tealAccent)" opacity="0.92" />
      <rect x="124" y="72" width="172" height="10" rx="3" fill="#E2E8F0" opacity="0.9" />
      <rect x="142" y="82" width="14" height="44" rx="2" fill="rgba(255,255,255,0.82)" />
      <rect x="176" y="82" width="14" height="44" rx="2" fill="rgba(255,255,255,0.82)" />
      <rect x="230" y="82" width="14" height="44" rx="2" fill="rgba(255,255,255,0.82)" />
      <rect x="264" y="82" width="14" height="44" rx="2" fill="rgba(255,255,255,0.82)" />
      <rect x="200" y="92" width="20" height="34" rx="3" fill="#0D9488" />
      <rect x="116" y="126" width="188" height="10" rx="3" fill="#CBD5E1" />

      {/* Digital citizen benefit cards */}
      <rect x="38" y="152" width="156" height="72" rx="10" fill="url(#govCardGrad)" stroke="rgba(255,255,255,0.22)" />
      <circle cx="62" cy="176" r="10" fill="#0D9488" />
      <path d="M58 176l3 3 6-6" stroke="#FFFFFF" strokeWidth="2.2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="82" y="170" width="90" height="7" rx="3.5" fill="rgba(255,255,255,0.85)" />
      <rect x="82" y="184" width="66" height="6" rx="3" fill="rgba(255,255,255,0.45)" />
      <rect x="52" y="202" width="124" height="8" rx="4" fill="rgba(20,184,166,0.35)" />

      <rect x="226" y="152" width="156" height="72" rx="10" fill="url(#govCardGrad)" stroke="rgba(255,255,255,0.22)" />
      <rect x="242" y="166" width="52" height="14" rx="7" fill="url(#tealAccent)" />
      <rect x="242" y="188" width="120" height="7" rx="3.5" fill="rgba(255,255,255,0.85)" />
      <rect x="242" y="202" width="92" height="6" rx="3" fill="rgba(255,255,255,0.45)" />
    </svg>
  );
}
