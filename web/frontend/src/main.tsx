import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";
import App from "./App";
import ExperienceApp from "./exp/ExperienceApp";
import { RootBoundary } from "./RootBoundary";

// The immersive city is the default. The earlier dashboard stays available at ?classic.
const classic = new URLSearchParams(location.search).has("classic");

createRoot(document.getElementById("root")!).render(<StrictMode>
    <RootBoundary>{classic ? <App /> : <ExperienceApp />}</RootBoundary>
  </StrictMode>);
