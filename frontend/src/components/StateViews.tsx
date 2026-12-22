"use client";

import React from "react";
import Link from "next/link";
import { AlertTriangle, Inbox, Loader2, RefreshCw } from "lucide-react";

export function LoadingState({ message }: { message: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="card-surface flex flex-col items-center justify-center px-6 py-12 text-center"
    >
      <Loader2 className="mb-3 h-6 w-6 animate-spin text-[#065F46]" aria-hidden="true" />
      <p className="text-sm font-semibold text-slate-900">{message}</p>
    </div>
  );
}

export function ErrorState({
  title,
  detail,
  onRetry,
}: {
  title: string;
  detail: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-[#B91C1C] bg-[#FEF2F2] px-5 py-4 text-slate-900"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#991B1B]" aria-hidden="true" />
        <div className="flex-1">
          <h2 className="text-sm font-bold text-[#991B1B]">{title}</h2>
          <p className="mt-0.5 text-xs text-[#991B1B]">{detail}</p>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 inline-flex min-h-[44px] items-center gap-2 rounded-lg border border-[#B91C1C] bg-white px-4 py-2 text-xs font-bold text-[#991B1B] hover:bg-red-50"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Muat Ulang
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  actionLabel,
  actionHref,
  onAction,
}: {
  title: string;
  description: string;
  actionLabel?: string;
  actionHref?: string;
  onAction?: () => void;
}) {
  return (
    <div className="card-surface flex flex-col items-center justify-center px-6 py-10 text-center">
      <Inbox className="mb-2.5 h-6 w-6 text-slate-600" aria-hidden="true" />
      <h3 className="text-sm font-bold text-slate-900">{title}</h3>
      <p className="mt-1 max-w-sm text-xs text-slate-600">{description}</p>
      {actionLabel && actionHref && (
        <Link
          href={actionHref}
          className="mt-4 inline-flex min-h-[44px] items-center rounded-lg bg-[#065F46] px-4 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
        >
          {actionLabel}
        </Link>
      )}
      {actionLabel && onAction && !actionHref && (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 inline-flex min-h-[44px] items-center rounded-lg bg-[#065F46] px-4 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}

export function SimulationBadge() {
  return (
    <span className="inline-flex items-center rounded border border-[#D97706] bg-[#FEF3C7] px-2 py-0.5 text-[11px] font-bold text-[#92400E]">
      Data Simulasi Laboratorium (TKT 3-4)
    </span>
  );
}
