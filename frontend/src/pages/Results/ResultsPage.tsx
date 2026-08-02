import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import {
  getSessionResultsFromBackend,
  type SessionResultsResponse,
} from "../../services/api/resultsService";


export default function ResultsPage() {
  const [searchParams] = useSearchParams();
  const sessionId = searchParams.get("sessionId");

  const [results, setResults] =
    useState<SessionResultsResponse | null>(null);

  const [status, setStatus] = useState<
    "loading" | "loaded" | "failed"
  >("loading");


  useEffect(() => {
    if (!sessionId) {
      return;
    }

    const validSessionId = sessionId;

    let isCancelled = false;
    let requestInProgress = false;

    async function loadResults() {
      if (requestInProgress) {
        return;
      }

      requestInProgress = true;

      try {
        const response =
          await getSessionResultsFromBackend(validSessionId);

        if (!isCancelled) {
          setResults(response);
          setStatus("loaded");
        }
      } catch {
        if (!isCancelled) {
          setStatus("failed");
        }
      } finally {
        requestInProgress = false;
      }
    }

    setStatus("loading");
    void loadResults();

    const refreshInterval = window.setInterval(() => {
      void loadResults();
    }, 2000);

    return () => {
      isCancelled = true;
      window.clearInterval(refreshInterval);
    };
  }, [sessionId]);


  if (!sessionId) {
    return <p>No session ID found.</p>;
  }

  return (
    <section className="page-card">
      <h1 className="page-title">
        Vehicle Count Results
      </h1>

      <p>Session ID: {sessionId}</p>

      {status === "loading" && (
        <p>Loading results...</p>
      )}

      {status === "failed" && (
        <p>
          Results are not ready yet. Retrying automatically...
        </p>
      )}

      {status === "loaded" && results && (
        <>
          <h2>
            Total Count: {results.total_count}
          </h2>

          <h3>Counts by Class</h3>

          {Object.keys(results.counts_by_class).length === 0 ? (
            <p>
              Processing is still running, or no moving vehicles
              have been detected yet.
            </p>
          ) : (
            <ul>
              {Object.entries(
                results.counts_by_class,
              ).map(([vehicleClass, count]) => (
                <li key={vehicleClass}>
                  {vehicleClass}: {count}
                </li>
              ))}
            </ul>
          )}

          <p>
            Results refresh automatically every 2 seconds.
          </p>
        </>
      )}
    </section>
  );
}
