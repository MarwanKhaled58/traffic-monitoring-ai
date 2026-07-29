import { Routes, Route } from "react-router-dom";

import MainLayout from "../layouts/MainLayout";

import HomePage from "../../pages/Home/HomePage";
import RecordingPage from "../../pages/Recording/RecordingPage";
import DrawLinePage from "../../pages/DrawLine/DrawLinePage";
import ProcessingPage from "../../pages/Processing/ProcessingPage";
import ResultsPage from "../../pages/Results/ResultsPage";

export default function AppRouter() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/recording" element={<RecordingPage />} />
        <Route path="/draw-line" element={<DrawLinePage />} />
        <Route path="/processing" element={<ProcessingPage />} />
        <Route path="/results" element={<ResultsPage />} />
      </Route>
    </Routes>
  );
}