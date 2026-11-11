"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { API_BASE_URL } from "../api/client";
import { DeploymentState } from "../api/types";

export interface LogLine {
  id: string;
  timestamp: string;
  level: "INFO" | "WARN" | "ERROR";
  message: string;
}

export interface UseDeploymentStreamReturn {
  connectionStatus: "connecting" | "connected" | "disconnected" | "error";
  state: DeploymentState;
  logs: LogLine[];
  rawLogs: string[];
  error: string | null;
  artifactHash: string | null;
  remediationCount: number;
  reconnect: () => void;
  clearLogs: () => void;
}

const MAX_LOG_BUFFER = 5000;

export function useDeploymentStream(
  deploymentId: string | null,
  initialState: DeploymentState = "QUEUED"
): UseDeploymentStreamReturn {
  const [connectionStatus, setConnectionStatus] = useState<
    "connecting" | "connected" | "disconnected" | "error"
  >("disconnected");
  const [state, setState] = useState<DeploymentState>(initialState);
  const [logs, setLogs] = useState<LogLine[]>([]);
  const [rawLogs, setRawLogs] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [artifactHash, setArtifactHash] = useState<string | null>(null);
  const [remediationCount, setRemediationCount] = useState<number>(0);

  const eventSourceRef = useRef<EventSource | null>(null);
  const retryAttemptRef = useRef<number>(0);
  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearLogs = useCallback(() => {
    setLogs([]);
    setRawLogs([]);
  }, []);

  const addLog = useCallback(
    (message: string, level: "INFO" | "WARN" | "ERROR" = "INFO") => {
      const logLine: LogLine = {
        id: Math.random().toString(36).slice(2, 9),
        timestamp: new Date().toLocaleTimeString(),
        level,
        message,
      };
      setLogs((prev) =>
        prev.length >= MAX_LOG_BUFFER
          ? [...prev.slice(-MAX_LOG_BUFFER + 1), logLine]
          : [...prev, logLine]
      );
      setRawLogs((prev) =>
        prev.length >= MAX_LOG_BUFFER
          ? [...prev.slice(-MAX_LOG_BUFFER + 1), message]
          : [...prev, message]
      );
    },
    []
  );

  const connect = useCallback(() => {
    if (!deploymentId || typeof window === "undefined") return;

    if (retryTimerRef.current) {
      clearTimeout(retryTimerRef.current);
      retryTimerRef.current = null;
    }

    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    setConnectionStatus("connecting");
    const streamUrl = `${API_BASE_URL.replace(
      /\/$/,
      ""
    )}/deployments/${deploymentId}/stream`;

    try {
      const es = new EventSource(streamUrl, { withCredentials: true });
      eventSourceRef.current = es;

      es.onopen = () => {
        retryAttemptRef.current = 0;
        setConnectionStatus("connected");
        addLog(
          `Connected to real-time deployment stream for ${deploymentId}`,
          "INFO"
        );
      };

      es.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);

          if (payload.event === "SNAPSHOT" && payload.data) {
            if (payload.data.state) setState(payload.data.state);
            if (payload.data.error) setError(payload.data.error);
            if (payload.data.remediation_history_count) {
              setRemediationCount(payload.data.remediation_history_count);
            }
          } else if (payload.event === "STATE_CHANGED" && payload.data) {
            const nextState = payload.data.state as DeploymentState;
            setState(nextState);
            addLog(`Pipeline state transitioned -> ${nextState}`, "INFO");
          } else if (payload.event === "STAGE_UPDATE" && payload.data) {
            if (typeof payload.data.attempt === "number") {
              setRemediationCount(payload.data.attempt);
            }
            if (payload.data.message) {
              addLog(String(payload.data.message), "INFO");
            }
          } else if (payload.event === "LOG" && payload.data) {
            const msg = payload.data.message || JSON.stringify(payload.data);
            const lvl =
              (payload.data.level as "INFO" | "WARN" | "ERROR") || "INFO";
            addLog(msg, lvl);
          } else if (payload.event === "COMPLETED" && payload.data) {
            if (payload.data.state) setState(payload.data.state);
            if (payload.data.artifact_hash)
              setArtifactHash(payload.data.artifact_hash);
            addLog(
              "Deployment pipeline execution finished successfully.",
              "INFO"
            );
          } else if (payload.event === "ERROR" && payload.data) {
            setState("ERROR");
            const errMsg =
              payload.data.error || "Execution error encountered";
            setError(errMsg);
            addLog(`Error: ${errMsg}`, "ERROR");
          }
        } catch {
          if (event.data) {
            addLog(event.data, "INFO");
          }
        }
      };

      es.onerror = () => {
        setConnectionStatus("disconnected");
        es.close();

        // Exponential backoff reconnect (1s, 2s, 4s, 8s, max 15s)
        const attempt = retryAttemptRef.current;
        if (attempt < 5) {
          const delayMs = Math.min(1000 * Math.pow(2, attempt), 15000);
          retryAttemptRef.current = attempt + 1;
          retryTimerRef.current = setTimeout(() => {
            connect();
          }, delayMs);
        }
      };
    } catch {
      setConnectionStatus("error");
    }
  }, [deploymentId, addLog]);

  useEffect(() => {
    connect();

    return () => {
      if (retryTimerRef.current) {
        clearTimeout(retryTimerRef.current);
      }
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, [connect]);

  return {
    connectionStatus,
    state,
    logs,
    rawLogs,
    error,
    artifactHash,
    remediationCount,
    reconnect: connect,
    clearLogs,
  };
}
