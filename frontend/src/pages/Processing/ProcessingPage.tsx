import { useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

export default function ProcessingPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const sessionId = searchParams.get("sessionId");

  useEffect(() => {
    if (!sessionId) {
      return;
    }

    const timer = setTimeout(() => {
      navigate(`/results?sessionId=${sessionId}`);
    }, 3000);

    return () => clearTimeout(timer);
  }, [navigate, sessionId]);

  if (!sessionId) {
    return <p>No session ID found for processing.</p>;
  }

  return (
    <section>
      <h1>Processing Session</h1>

      <p>Session ID: {sessionId}</p>

      <p>Processing uploaded video segments...</p>

      <p>Please wait.</p>
    </section>
  );
}
