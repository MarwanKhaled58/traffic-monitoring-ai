import { useState } from "react";
import { useNavigate } from "react-router-dom";


import { sessionService } from "../../services/api/sessionService";

export default function HomePage() {
  const navigate = useNavigate();
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleStartSession() {
    try {
      setIsCreating(true);
      setError(null);

const response = await sessionService.createSession();

      navigate(`/recording?sessionId=${response.sessionId}`);
    } catch {
      setError("Failed to create session. Please try again.");
    } finally {
      setIsCreating(false);
    }
  }

  return (
    <section>
      <h1>Traffic Monitoring AI</h1>

      <p>
        Start a monitoring session, record road footage in 15-minute segments,
        and prepare it for AI vehicle counting.
      </p>

      <button onClick={handleStartSession} disabled={isCreating}>
        {isCreating ? "Creating Session..." : "Start Monitoring Session"}
      </button>

      {error && <p>{error}</p>}
    </section>
  );
}
