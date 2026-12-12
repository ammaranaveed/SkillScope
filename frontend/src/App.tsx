import Layout from "./components/Layout";
import { Card } from "./components/ui";
import { useHashRoute } from "./lib/hooks";
import Jobs from "./pages/Jobs";
import Overview from "./pages/Overview";
import Predict from "./pages/Predict";

function NotFound() {
  return (
    <Card className="mx-auto max-w-lg p-10 text-center" spotlight={false}>
      <p className="font-display text-2xl font-semibold">Page not found</p>
      <p className="text-muted mt-2">That page does not exist.</p>
      <a href="#/" className="btn btn-primary mt-6">
        Back to the overview
      </a>
    </Card>
  );
}

function renderPage(route: string) {
  switch (route) {
    case "/":
      return <Overview />;
    case "/jobs":
      return <Jobs />;
    case "/predict":
      return <Predict />;
    default:
      return <NotFound />;
  }
}

export default function App() {
  const route = useHashRoute();
  return (
    <Layout route={route}>
      {/* The key makes the page play its rise-in animation each time you navigate. */}
      <div key={route} className="rise">
        {renderPage(route)}
      </div>
    </Layout>
  );
}