import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  RefreshCw,
  Sparkles,
  Zap,
  TrendingUp,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { streamCreditAdvice } from "../lib/api";

// ── Score band helpers ─────────────────────────────────────────────────────────
const SCORE_BANDS = [
  {
    label: "Poor",
    min: 500,
    max: 579,
    color: "text-red-600",
    bg: "bg-red-50",
    border: "border-red-200",
  },
  {
    label: "Fair",
    min: 580,
    max: 669,
    color: "text-orange-600",
    bg: "bg-orange-50",
    border: "border-orange-200",
  },
  {
    label: "Good",
    min: 670,
    max: 739,
    color: "text-yellow-600",
    bg: "bg-yellow-50",
    border: "border-yellow-200",
  },
  {
    label: "Very Good",
    min: 740,
    max: 799,
    color: "text-teal-600",
    bg: "bg-teal-50",
    border: "border-teal-200",
  },
  {
    label: "Excellent",
    min: 800,
    max: 850,
    color: "text-green-600",
    bg: "bg-green-50",
    border: "border-green-200",
  },
];

function getScoreBand(score) {
  return (
    SCORE_BANDS.find((b) => score >= b.min && score <= b.max) || SCORE_BANDS[0]
  );
}

function getNextThreshold(score) {
  const idx = SCORE_BANDS.findIndex((b) => score >= b.min && score <= b.max);
  if (idx === -1 || idx === SCORE_BANDS.length - 1) return null;
  return SCORE_BANDS[idx + 1].min;
}

function crossesBandBoundary(score, delta) {
  const currentBand = getScoreBand(score);
  const projectedBand = getScoreBand(
    Math.max(500, Math.min(850, score + delta)),
  );
  return projectedBand.label !== currentBand.label && delta > 0;
}

// ── Safe inline markdown renderer (no dangerouslySetInnerHTML / XSS) ──────────
function renderInline(text) {
  const parts = [];
  const regex = /(\*\*.*?\*\*|_(?!_).*?_)/g;
  let lastIndex = 0;
  let match;
  let idx = 0;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      parts.push(<strong key={idx++}>{token.slice(2, -2)}</strong>);
    } else if (token.startsWith("_") && token.endsWith("_")) {
      parts.push(<em key={idx++}>{token.slice(1, -1)}</em>);
    } else {
      parts.push(token);
    }
    lastIndex = regex.lastIndex;
  }
  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts;
}

function renderMarkdown(text) {
  if (!text) return [];
  const lines = text.split("\n");
  const elements = [];
  let key = 0;

  for (const line of lines) {
    if (line.startsWith("### ")) {
      elements.push(
        <h3 key={key++} className="text-sm font-bold text-gray-800 mt-3 mb-1">
          {line.slice(4)}
        </h3>,
      );
    } else if (line.startsWith("## ")) {
      elements.push(
        <h2 key={key++} className="text-base font-bold text-gray-900 mt-2 mb-1">
          {line.slice(3)}
        </h2>,
      );
    } else if (line.startsWith("- ")) {
      elements.push(
        <li key={key++} className="text-sm text-gray-700 ml-4 list-disc">
          {renderInline(line.slice(2))}
        </li>,
      );
    } else if (line.trim() === "") {
      elements.push(<div key={key++} className="h-1" />);
    } else {
      elements.push(
        <p key={key++} className="text-sm text-gray-700">
          {renderInline(line)}
        </p>,
      );
    }
  }
  return elements;
}

// ── Component ──────────────────────────────────────────────────────────────────
export default function CreditAdvisorPanel({
  simulatorInputs,
  userProfile,
  currentScore,
}) {
  const [streamedText, setStreamedText] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [isError, setIsError] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [hasInteracted, setHasInteracted] = useState(false);

  const abortControllerRef = useRef(null);
  const debounceTimerRef = useRef(null);

  const score = currentScore || 650;
  const band = getScoreBand(score);
  const nextThreshold = getNextThreshold(score);

  // Use actual simulation score change if provided, otherwise derive from streamed text
  const simulationScoreChange =
    simulatorInputs?.simulation_score_change ?? null;
  const simulationPredictedScore =
    simulatorInputs?.simulation_predicted_score ?? null;

  // Detect score delta from streamed text (rough heuristic for milestone highlight)
  const [scoreDelta, setScoreDelta] = useState(0);

  const triggerAdviceRequest = (signal) => {
    if (!simulatorInputs || !userProfile) return;

    setStreamedText("");
    setIsStreaming(true);
    setIsError(false);
    setErrorMessage("");

    const payload = {
      current_credit_score: Math.max(500, score), // API requires >= 500
      simulator_input: {
        action_type: simulatorInputs.action_type || "unknown",
        parameters: {
          ...simulatorInputs.parameters,
          // Pass actual simulation result so AI narrates the real impact
          ...(simulationScoreChange !== null && {
            _simulation_score_change: simulationScoreChange,
            _simulation_predicted_score: simulationPredictedScore,
          }),
        },
      },
      user_profile: {
        monthly_income: userProfile.monthly_income || 50000,
        monthly_expenses: userProfile.monthly_expenses || 25000,
        existing_emis: userProfile.existing_emis || 5000,
        age: userProfile.age || 30,
        employment_type: userProfile.employment_type || "salaried",
        credit_age_months: userProfile.credit_age_months || 36,
        account_types: userProfile.account_types || ["credit_card"],
      },
    };

    streamCreditAdvice(
      payload,
      (chunk) => setStreamedText((prev) => prev + chunk),
      () => setIsStreaming(false),
      (err) => {
        setIsError(true);
        setErrorMessage(err);
        setIsStreaming(false);
      },
      signal,
    );
  };

  useEffect(() => {
    if (!simulatorInputs) return;
    setHasInteracted(true);

    clearTimeout(debounceTimerRef.current);
    debounceTimerRef.current = setTimeout(() => {
      if (abortControllerRef.current) abortControllerRef.current.abort();
      abortControllerRef.current = new AbortController();
      triggerAdviceRequest(abortControllerRef.current.signal);
    }, 400);

    return () => clearTimeout(debounceTimerRef.current);
  }, [
    simulatorInputs?.action_type,
    JSON.stringify(simulatorInputs?.parameters),
    simulationScoreChange,
  ]);

  const handleRetry = () => {
    if (abortControllerRef.current) abortControllerRef.current.abort();
    abortControllerRef.current = new AbortController();
    triggerAdviceRequest(abortControllerRef.current.signal);
  };

  const showMilestone = crossesBandBoundary(score, scoreDelta);

  return (
    <Card className="border-2 border-teal-200 bg-gradient-to-br from-teal-50 to-emerald-50 h-full">
      {/* Header */}
      <CardHeader className="bg-gradient-to-r from-teal-600 to-emerald-600 text-white rounded-t-lg pb-3">
        <CardTitle className="flex items-center space-x-2 text-base">
          <Sparkles className="h-4 w-4" />
          <span>AI Credit Advisor</span>
          {isStreaming && (
            <span className="ml-auto text-xs bg-white/20 px-2 py-0.5 rounded-full animate-pulse">
              Live
            </span>
          )}
        </CardTitle>

        {/* Score Band */}
        <div
          className={`mt-2 inline-flex items-center space-x-2 px-3 py-1 rounded-full text-xs font-medium ${band.bg} ${band.color} ${band.border} border`}
        >
          <span>{band.label}</span>
          <span className="opacity-60">·</span>
          <span>
            {band.min}–{band.max}
          </span>
          {nextThreshold && (
            <>
              <span className="opacity-60">·</span>
              <span>
                {nextThreshold - score} pts to{" "}
                {getScoreBand(nextThreshold).label}
              </span>
            </>
          )}
          {!nextThreshold && <span className="ml-1">🏆 Excellent!</span>}
        </div>
      </CardHeader>

      <CardContent className="p-4 space-y-3">
        {/* Simulation result summary — shows actual score change when available */}
        {simulationScoreChange !== null &&
          simulationPredictedScore !== null && (
            <div
              className={`rounded-lg px-4 py-2 text-sm font-medium flex items-center space-x-2 ${
                simulationScoreChange < 0
                  ? "bg-red-50 border border-red-200 text-red-700"
                  : simulationScoreChange > 0
                    ? "bg-teal-50 border border-teal-200 text-teal-700"
                    : "bg-gray-50 border border-gray-200 text-gray-700"
              }`}
            >
              <TrendingUp className="h-4 w-4 flex-shrink-0" />
              <span>
                Your simulated action results in a{" "}
                <strong>
                  {simulationScoreChange > 0 ? "+" : ""}
                  {simulationScoreChange} point change
                </strong>{" "}
                (from {score} → {simulationPredictedScore}).
              </span>
            </div>
          )}

        {/* Idle state */}
        {!hasInteracted && (
          <div className="text-center py-8 space-y-3">
            <Sparkles className="h-10 w-10 text-teal-300 mx-auto" />
            <p className="text-sm font-medium text-teal-700">
              Adjust the simulator to get real-time AI advice
            </p>
            <p className="text-xs text-teal-500">
              Tips will update automatically as you change the parameters
            </p>
          </div>
        )}

        {/* Loading skeleton */}
        {isStreaming && streamedText === "" && (
          <div className="space-y-2 animate-pulse">
            <div className="h-3 bg-teal-200 rounded w-3/4" />
            <div className="h-3 bg-teal-200 rounded w-full" />
            <div className="h-3 bg-teal-200 rounded w-5/6" />
            <div className="h-3 bg-teal-200 rounded w-2/3" />
          </div>
        )}

        {/* Streamed advice */}
        {streamedText && (
          <div className="space-y-1 text-sm">
            {renderMarkdown(streamedText)}
            {isStreaming && (
              <span className="inline-block w-1.5 h-4 bg-teal-600 animate-pulse ml-0.5 align-middle" />
            )}
          </div>
        )}

        {/* Error state */}
        {isError && (
          <div className="space-y-2">
            <div className="flex items-start space-x-2 text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">
              <AlertCircle className="h-4 w-4 mt-0.5 flex-shrink-0" />
              <p className="text-xs">
                {errorMessage || "Failed to load advice. Please try again."}
              </p>
            </div>
            <Button
              size="sm"
              variant="outline"
              onClick={handleRetry}
              className="w-full border-teal-300 text-teal-700 hover:bg-teal-50"
            >
              <RefreshCw className="h-3 w-3 mr-1" />
              Retry
            </Button>
          </div>
        )}

        {/* Quick Win / Long Game legend */}
        {hasInteracted && !isError && (
          <div className="flex items-center space-x-3 pt-2 border-t border-teal-100 text-xs text-gray-500">
            <span className="flex items-center space-x-1">
              <Zap className="h-3 w-3 text-yellow-500" />
              <span>Quick Win = within 30 days</span>
            </span>
            <span className="flex items-center space-x-1">
              <TrendingUp className="h-3 w-3 text-teal-500" />
              <span>Long Game = 30+ days</span>
            </span>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
