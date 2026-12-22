"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import {
  API_BASE_URL,
  ActiveRole,
  RealtimeSyncEvent,
  RecentEventsResponse,
} from "@/lib/api";

export type SyncStatus = "connecting" | "live" | "polling";

interface RoleContextValue {
  role: ActiveRole;
  setRole: (next: ActiveRole) => void;
  selectedOrgId: number | null;
  setSelectedOrgId: (orgId: number | null) => void;
  roleLabel: string;
  syncStatus: SyncStatus;
  dataVersion: number;
  lastEvent: RealtimeSyncEvent | null;
  dismissLastEvent: () => void;
}

const ROLE_LABELS: Record<ActiveRole, string> = {
  waste_generator: "Penghasil Limbah",
  recycler_processor: "Mitra Pengolah",
  environmental_auditor: "Auditor ESG/Pertek",
};

function isValidRole(value: string | null): value is ActiveRole {
  return (
    value === "waste_generator" ||
    value === "recycler_processor" ||
    value === "environmental_auditor"
  );
}

const RoleContext = createContext<RoleContextValue>({
  role: "waste_generator",
  setRole: () => {},
  selectedOrgId: null,
  setSelectedOrgId: () => {},
  roleLabel: ROLE_LABELS.waste_generator,
  syncStatus: "connecting",
  dataVersion: 0,
  lastEvent: null,
  dismissLastEvent: () => {},
});

export function RoleProvider({ children }: { children: React.ReactNode }) {
  const [role, setRoleState] = useState<ActiveRole>("waste_generator");
  const [selectedOrgId, setSelectedOrgId] = useState<number | null>(null);
  const [syncStatus, setSyncStatus] = useState<SyncStatus>("connecting");
  const [dataVersion, setDataVersion] = useState<number>(0);
  const [lastEvent, setLastEvent] = useState<RealtimeSyncEvent | null>(null);

  const latestSeqRef = useRef<number>(0);
  const broadcastRef = useRef<BroadcastChannel | null>(null);
  const refreshTimerRef = useRef<number | null>(null);

  useEffect(() => {
    try {
      const params = new URLSearchParams(window.location.search);
      const fromUrl = params.get("pov");
      const fromTab = window.sessionStorage.getItem("sirkulartrace_tab_role");
      const fromGlobal = window.localStorage.getItem("sirkulartrace_role");

      if (isValidRole(fromUrl)) {
        setRoleState(fromUrl);
        window.sessionStorage.setItem("sirkulartrace_tab_role", fromUrl);
      } else if (isValidRole(fromTab)) {
        setRoleState(fromTab);
      } else if (isValidRole(fromGlobal)) {
        setRoleState(fromGlobal);
        window.sessionStorage.setItem("sirkulartrace_tab_role", fromGlobal);
      }
    } catch {
      // Ignore storage access errors in restricted browsers.
    }
  }, []);

  const scheduleRefresh = useCallback(() => {
    if (refreshTimerRef.current !== null) {
      window.clearTimeout(refreshTimerRef.current);
    }
    refreshTimerRef.current = window.setTimeout(() => {
      refreshTimerRef.current = null;
      setDataVersion((v) => v + 1);
    }, 120);
  }, []);

  const applyIncomingEvent = useCallback(
    (ev: RealtimeSyncEvent, fromBroadcast = false) => {
      if (typeof ev.id !== "number" || ev.id <= latestSeqRef.current) {
        return;
      }
      latestSeqRef.current = ev.id;
      setLastEvent(ev);
      scheduleRefresh();

      if (!fromBroadcast && broadcastRef.current) {
        try {
          broadcastRef.current.postMessage(ev);
        } catch {
          // Ignore BroadcastChannel serialization/post errors.
        }
      }
    },
    [scheduleRefresh]
  );

  const fetchMissedEvents = useCallback(async () => {
    try {
      const res = await fetch(
        `${API_BASE_URL}/api/events/recent?since_id=${latestSeqRef.current}`,
        { cache: "no-store" }
      );
      if (!res.ok) return;
      const body = (await res.json()) as RecentEventsResponse;
      if (Array.isArray(body.events) && body.events.length > 0) {
        for (const ev of body.events) {
          applyIncomingEvent(ev);
        }
      } else if (typeof body.revision === "number" && body.revision > latestSeqRef.current) {
        latestSeqRef.current = body.revision;
        scheduleRefresh();
      }
    } catch {
      // Retry cleanly on next heartbeat or reconnect.
    }
  }, [applyIncomingEvent, scheduleRefresh]);

  useEffect(() => {
    if (typeof window === "undefined") return;

    if (typeof BroadcastChannel !== "undefined") {
      try {
        const channel = new BroadcastChannel("sirkulartrace_sync");
        broadcastRef.current = channel;
        channel.onmessage = (msg: MessageEvent<RealtimeSyncEvent>) => {
          if (msg.data && typeof msg.data.id === "number") {
            applyIncomingEvent(msg.data, true);
          }
        };
      } catch {
        broadcastRef.current = null;
      }
    }

    let sse: EventSource | null = null;
    let pollTimer: number | null = null;

    const startFallbackPolling = () => {
      if (pollTimer !== null) return;
      pollTimer = window.setInterval(() => {
        void fetchMissedEvents();
      }, 4000);
    };

    const stopFallbackPolling = () => {
      if (pollTimer !== null) {
        window.clearInterval(pollTimer);
        pollTimer = null;
      }
    };

    if (typeof EventSource !== "undefined") {
      sse = new EventSource(`${API_BASE_URL}/api/events/stream`);

      sse.addEventListener("connected", (evt: MessageEvent) => {
        setSyncStatus("live");
        stopFallbackPolling();
        try {
          const info = JSON.parse(evt.data) as { revision?: number };
          const rev = typeof info.revision === "number" ? info.revision : 0;
          if (latestSeqRef.current === 0) {
            latestSeqRef.current = rev;
          } else if (rev > latestSeqRef.current) {
            void fetchMissedEvents();
          }
        } catch {
          // Ignore malformed handshake payload.
        }
      });

      sse.addEventListener("circulartrace", (evt: MessageEvent) => {
        setSyncStatus("live");
        stopFallbackPolling();
        try {
          const parsed = JSON.parse(evt.data) as RealtimeSyncEvent;
          applyIncomingEvent(parsed, false);
        } catch {
          // Ignore malformed event payload.
        }
      });

      sse.onerror = () => {
        setSyncStatus("polling");
        startFallbackPolling();
      };
    } else {
      setSyncStatus("polling");
      startFallbackPolling();
    }

    const onVisibilityChange = () => {
      if (document.visibilityState === "visible") {
        void fetchMissedEvents();
      }
    };
    document.addEventListener("visibilitychange", onVisibilityChange);

    return () => {
      document.removeEventListener("visibilitychange", onVisibilityChange);
      stopFallbackPolling();
      if (sse) {
        sse.close();
      }
      if (broadcastRef.current) {
        broadcastRef.current.close();
        broadcastRef.current = null;
      }
      if (refreshTimerRef.current !== null) {
        window.clearTimeout(refreshTimerRef.current);
        refreshTimerRef.current = null;
      }
    };
  }, [applyIncomingEvent, fetchMissedEvents]);

  const setRole = (next: ActiveRole) => {
    setRoleState(next);
    setSelectedOrgId(null);
    try {
      window.sessionStorage.setItem("sirkulartrace_tab_role", next);
      window.localStorage.setItem("sirkulartrace_role", next);
    } catch {
      // Ignore storage errors.
    }
  };

  const dismissLastEvent = useCallback(() => {
    setLastEvent(null);
  }, []);

  return (
    <RoleContext.Provider
      value={{
        role,
        setRole,
        selectedOrgId,
        setSelectedOrgId,
        roleLabel: ROLE_LABELS[role],
        syncStatus,
        dataVersion,
        lastEvent,
        dismissLastEvent,
      }}
    >
      {children}
    </RoleContext.Provider>
  );
}

export function useRole() {
  return useContext(RoleContext);
}
