import React from "react";
import ReactDOM from "react-dom/client";
import "./index.css";
import App from "./App";
import { perf } from "./lib/firebase";
import { GoogleReCaptchaProvider } from "react-google-recaptcha-v3";

if (perf) {
  console.debug("Firebase Performance Monitoring active");
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <GoogleReCaptchaProvider
      reCaptchaKey={import.meta.env.VITE_RECAPTCHA_SITE_KEY}
      scriptProps={{ async: true, defer: true }}
    >
      <App />
    </GoogleReCaptchaProvider>
  </React.StrictMode>,
);
