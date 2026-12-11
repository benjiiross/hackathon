import { createRootRoute, createRoute, createRouter, RouterProvider } from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { MissionControl } from "@/components/MissionControl";
import "@/styles.css";

function Home() {
  const params = new URLSearchParams(window.location.search);
  const speed = Number(params.get("speed")) || 1;
  return <MissionControl initialRun={params.get("run")} initialSpeed={speed} />;
}

const rootRoute = createRootRoute();
const indexRoute = createRoute({ getParentRoute: () => rootRoute, path: "/", component: Home });
const router = createRouter({ routeTree: rootRoute.addChildren([indexRoute]) });

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <RouterProvider router={router} />
  </StrictMode>,
);
