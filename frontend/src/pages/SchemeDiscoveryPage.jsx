import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  Compass,
  Info,
  Loader2,
  RefreshCw,
  Search,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { Link } from "react-router-dom";
import AlertBanner from "../components/AlertBanner";
import PortalShell from "../components/PortalShell";
import SchemeRecommendationCard from "../components/SchemeRecommendationCard";
import { useAuth } from "../context/AuthContext";
import { ALL_INDIAN_STATES } from "../data/indianLocations";
import { OCCUPATION_CATEGORY_OPTIONS, formatOptionLabel } from "../data/profileOptions";
import { extractApiErrorMessage } from "../services/api";
import { profileService } from "../services/profileService";
import { schemeService } from "../services/schemeService";
import { useLanguage } from "../context/LanguageContext";

const DEFAULT_CATEGORIES = [
  "Education",
  "Agriculture",
  "Employment",
  "Women and Child Welfare",
  "Housing",
  "Healthcare",
  "Entrepreneurship",
  "Social Welfare",
  "Financial Assistance",
];

const EXAMPLE_QUERIES = [
  "I am an undergraduate student from Telangana. Show me government education assistance schemes.",
  "I am a small farmer looking for agriculture investment support and crop insurance.",
  "Micro-business loan and skill development support for self-employed citizens.",
];

export default function SchemeDiscoveryPage() {
  const { tr } = useLanguage();
  const { user } = useAuth();

  const [profile, setProfile] = useState(null);
  const [categories, setCategories] = useState(DEFAULT_CATEGORIES);
  const [queryText, setQueryText] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("");
  const [selectedState, setSelectedState] = useState("");
  const [selectedOccupation, setSelectedOccupation] = useState("");
  const [hasLoadedProfile, setHasLoadedProfile] = useState(false);
  const skipNextFilterEffectRef = useRef(false);

  const [discoveryResult, setDiscoveryResult] = useState(null);
  const [catalogSchemes, setCatalogSchemes] = useState([]);
  const [isLoadingInitial, setIsLoadingInitial] = useState(true);
  const [isDiscovering, setIsDiscovering] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    let active = true;
    async function loadInitialData() {
      setIsLoadingInitial(true);
      try {
        const [profileData, categoryList] = await Promise.all([
          profileService.getMyProfile().catch(() => null),
          schemeService.listCategories().catch(() => []),
        ]);
        if (!active) return;

        setProfile(profileData);
        const initState = profileData?.location?.state || "";
        const initOcc = profileData?.occupation?.occupation_category || "";
        if (initState) setSelectedState(initState);
        if (initOcc) setSelectedOccupation(initOcc);
        if (Array.isArray(categoryList) && categoryList.length > 0) {
          setCategories(categoryList.map((c) => c.category_name));
        }

        const eligibleRes = schemeService.getEligibleSchemes
          ? await schemeService
              .getEligibleSchemes({
                occupation_category: initOcc || undefined,
                state: initState || undefined,
              })
              .catch(() => null)
          : null;
        if (!active) return;

        if (eligibleRes?.items) {
          setCatalogSchemes(eligibleRes.items);
        } else {
          const schemeList = await schemeService.listSchemes({ limit: 12 }).catch(() => ({ items: [] }));
          if (active) setCatalogSchemes(schemeList?.items || []);
        }
        skipNextFilterEffectRef.current = true;
        setHasLoadedProfile(true);
      } finally {
        if (active) setIsLoadingInitial(false);
      }
    }
    loadInitialData();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!hasLoadedProfile || !schemeService.getEligibleSchemes) return undefined;
    if (skipNextFilterEffectRef.current) {
      skipNextFilterEffectRef.current = false;
      return undefined;
    }
    let active = true;
    async function refreshEligibleByFilters() {
      try {
        const res = await schemeService.getEligibleSchemes({
          occupation_category: selectedOccupation || "",
          category: selectedCategory || undefined,
          state: selectedState,
        });
        if (active && res?.items) {
          setCatalogSchemes(res.items);
        }
      } catch {
        /* Keep existing list on transient error */
      }
    }
    refreshEligibleByFilters();
    return () => {
      active = false;
    };
  }, [hasLoadedProfile, selectedOccupation, selectedCategory, selectedState]);

  async function runDiscovery(overrideQuery = null) {
    setErrorMsg("");
    setIsDiscovering(true);
    const activeQuery = (overrideQuery !== null ? overrideQuery : queryText).trim();
    const categoryArray = selectedCategory ? [selectedCategory] : [];

    try {
      const payload = {
        categories: categoryArray,
        state: selectedState || null,
        occupation_category: selectedOccupation,
        top_k: 6,
      };
      let result;
      if (activeQuery.length >= 3) {
        result = await schemeService.searchSchemesWithAgent({
          ...payload,
          query: activeQuery,
        });
      } else {
        result = await schemeService.discoverSchemes({
          ...payload,
          query: activeQuery || null,
        });
      }
      setDiscoveryResult(result);
    } catch (error) {
      setErrorMsg(
        extractApiErrorMessage(error, tr("Unable to complete AI scheme discovery. Please retry."))
      );
    } finally {
      setIsDiscovering(false);
    }
  }

  function handleFormSubmit(event) {
    event.preventDefault();
    runDiscovery();
  }

  const displayedRecommendations = discoveryResult?.recommendations || [];

  return (
    <PortalShell>
      <div className="mx-auto max-w-6xl space-y-6">
        {/* Top Hero Banner */}
        <section className="rounded-2xl bg-gradient-to-r from-gov-navy via-gov-blue to-gov-slate p-6 text-white shadow-md sm:p-8">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-gov-teal/20 px-3 py-1 text-xs font-semibold text-teal-200 ring-1 ring-teal-300/30">
                <Compass className="h-3.5 w-3.5" aria-hidden="true" /> {tr("AI Scheme Discovery Agent")} </span>
              <h1 className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl"> {tr("Discover Government Schemes,")} {profile?.personal?.full_name || user?.full_name || "Citizen"}
              </h1>
              <p className="mt-1.5 max-w-2xl text-sm text-slate-200"> {tr("Describe what assistance you are looking for or let our LangGraph RAG agent search verified central and state welfare schemes tailored to your citizen profile.")} </p>
            </div>

            {/* Citizen Profile Quick Context */}
            <div className="rounded-xl bg-white/10 p-4 text-xs backdrop-blur-sm ring-1 ring-white/15 lg:min-w-[260px]">
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-semibold text-teal-200">
                  <UserCheck className="h-4 w-4" aria-hidden="true" /> {tr("Profile Context")} </span>
                <Link to="/profile/edit" className="text-white underline hover:text-teal-200">
                  {profile ? tr("Edit") : "Setup"}
                </Link>
              </div>
              {profile ? (
                <div className="mt-2 space-y-1 text-slate-100">
                  <p> {tr("Location:")} <strong>{profile.location.state}</strong> ({profile.location.district})
                  </p>
                  <p> {tr("Occupation:")}{" "}
                    <strong className="capitalize">
                      {(profile.occupation?.occupation_category || "Not specified").replace(/_/g, " ")}
                    </strong>
                  </p>
                  <p> {tr("Completion:")} <strong>{profile.completion?.percentage ?? 0}%</strong>
                  </p>
                </div>
              ) : (
                <p className="mt-2 text-slate-200"> {tr("No citizen profile yet. Complete your profile for stronger personalized matching.")} </p>
              )}
            </div>
          </div>
        </section>

        {/* AI Search & Filter Panel */}
        <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <form onSubmit={handleFormSubmit} className="space-y-4">
            <div>
              <label htmlFor="scheme-query" className="mb-1.5 block text-sm font-semibold text-gov-navy"> {tr("Ask the Scheme Discovery Agent (Natural Language Search)")} </label>
              <div className="relative">
                <Search
                  className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-slate-400"
                  aria-hidden="true"
                />
                <textarea
                  id="scheme-query"
                  rows={2}
                  value={queryText}
                  onChange={(e) => setQueryText(e.target.value)}
                  placeholder={tr("Example: I am an undergraduate student from Telangana. Show me government education assistance schemes.")}
                  className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900 placeholder:text-slate-400 focus:border-gov-teal"
                />
              </div>

              {/* Example query chips */}
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <span className="text-xs font-medium text-slate-500">{tr("Try:")}</span>
                {EXAMPLE_QUERIES.map((example) => (
                  <button
                    key={example}
                    type="button"
                    onClick={() => setQueryText(example)}
                    className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-left text-xs text-slate-600 transition hover:border-gov-teal hover:text-gov-navy"
                  >
                    {example.length > 58 ? `${example.slice(0, 58)}...` : example}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-4">
              <div>
                <label htmlFor="filter-occupation" className="mb-1 block text-xs font-medium text-slate-700"> {tr("Occupation Role")} </label>
                <select
                  id="filter-occupation"
                  value={selectedOccupation}
                  onChange={(e) => {
                    setSelectedOccupation(e.target.value);
                    setDiscoveryResult(null);
                  }}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="">{tr("All Occupations")}</option>
                  {OCCUPATION_CATEGORY_OPTIONS.map((occ) => (
                    <option key={occ.value} value={occ.value}>
                      {tr(occ.label)}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="filter-category" className="mb-1 block text-xs font-medium text-slate-700"> {tr("Scheme Category")} </label>
                <select
                  id="filter-category"
                  value={selectedCategory}
                  onChange={(e) => setSelectedCategory(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="">{tr("All Categories")}</option>
                  {categories.map((cat) => (
                    <option key={cat} value={cat}>
                      {cat}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="filter-state" className="mb-1 block text-xs font-medium text-slate-700"> {tr("State / Region Focus")} </label>
                <select
                  id="filter-state"
                  value={selectedState}
                  onChange={(e) => setSelectedState(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="">{tr("All India / Central + All States")}</option>
                  {ALL_INDIAN_STATES.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-end">
                <button
                  type="submit"
                  disabled={isDiscovering}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-gov-teal px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-gov-tealDark disabled:opacity-60"
                >
                  {isDiscovering ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> {tr("Discovering Schemes...")} </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" aria-hidden="true" /> {tr("Discover Schemes")} </>
                  )}
                </button>
              </div>
            </div>
          </form>

          {errorMsg && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <div className="flex-1">
                <AlertBanner variant="error" message={errorMsg} onDismiss={() => setErrorMsg("")} />
              </div>
              <button
                type="button"
                onClick={() => runDiscovery()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-gov-navy hover:bg-slate-50"
              >
                <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" /> {tr("Retry Discovery")} </button>
            </div>
          )}
        </section>

        {/* Agent Pipeline Trace (reported honestly after completion) */}
        {isDiscovering && (
          <section className="flex items-center gap-3 rounded-xl border border-teal-200 bg-teal-50 p-5 text-sm text-gov-navy">
            <Loader2 className="h-5 w-5 animate-spin text-gov-teal shrink-0" aria-hidden="true" />
            <div>
              <p className="font-semibold">{tr("Running LangGraph Discovery & RAG Pipeline...")}</p>
              <p className="text-xs text-slate-600"> {tr("Retrieving profile context, analyzing search intent, querying ChromaDB and verified scheme records, ranking relevance, and verifying source citations.")} </p>
            </div>
          </section>
        )}

        {discoveryResult && !isDiscovering && (
          <section className="space-y-4">
            {/* Completed Stage Breakdown */}
            {discoveryResult.agent_stages?.length > 0 && (
              <div className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
                <p className="mb-2.5 text-xs font-semibold uppercase tracking-wide text-slate-500"> {tr("Discovery Workflow Stages Completed")} </p>
                <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                  {discoveryResult.agent_stages.map((st, index) => (
                    <div
                      key={`${st.stage}-${index}`}
                      className="flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2 text-xs"
                    >
                      <CheckCircle2
                        className="mt-0.5 h-3.5 w-3.5 shrink-0 text-gov-teal"
                        aria-hidden="true"
                      />
                      <div>
                        <p className="font-semibold text-gov-navy">{st.title}</p>
                        <p className="text-slate-600">{st.detail}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Disclaimer Banner */}
            <div className="flex items-start gap-2.5 rounded-xl border border-blue-200 bg-blue-50 px-4 py-3 text-xs text-gov-navy">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-gov-slate" aria-hidden="true" />
              <p>{discoveryResult.disclaimer}</p>
            </div>

            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold text-gov-navy"> {tr("Recommended Schemes (")}{displayedRecommendations.length})
              </h2>
            </div>

            {displayedRecommendations.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center">
                <p className="text-base font-semibold text-gov-navy"> {tr("No verified scheme records matched your current filters.")} </p>
                <p className="mt-1 text-sm text-slate-600">
                  {(discoveryResult.intent_summary?.reflection_notes || []).join(" ") ||
                    tr("Try clearing the category or state filter and searching again.")}
                </p>
              </div>
            ) : (
              <div className="grid gap-5 md:grid-cols-2">
                {displayedRecommendations.map((scheme) => (
                  <SchemeRecommendationCard key={scheme.scheme_id} scheme={scheme} />
                ))}
              </div>
            )}
          </section>
        )}

        {/* Eligible Schemes Section based on Occupation Role */}
        {!discoveryResult && !isDiscovering && (
          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-xl font-bold text-gov-navy">
                  {selectedOccupation
                    ? `${tr("Eligible Schemes to Apply")} (${tr(
                        formatOptionLabel(OCCUPATION_CATEGORY_OPTIONS, selectedOccupation)
                      )})`
                    : tr("Eligible Schemes to Apply")}
                </h2>
                <p className="text-xs text-slate-500">
                  {selectedOccupation
                    ? tr("Filtered according to your occupation role and profile criteria.")
                    : tr("Showing verified schemes available to apply.")}
                </p>
              </div>
              <span className="text-xs text-slate-500"> {tr('Click "Discover Schemes" above for AI-ranked recommendations')} </span>
            </div>

            {isLoadingInitial ? (
              <div className="flex items-center justify-center rounded-xl bg-white p-10 shadow-sm ring-1 ring-slate-200">
                <Loader2 className="h-6 w-6 animate-spin text-gov-teal" aria-hidden="true" />
              </div>
            ) : catalogSchemes.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center">
                <p className="text-sm font-medium text-slate-700"> {tr("No eligible schemes matched the selected occupation and filters.")} </p>
              </div>
            ) : (
              <div className="grid gap-5 md:grid-cols-2">
                {catalogSchemes.map((scheme) => (
                  <SchemeRecommendationCard
                    key={scheme.id}
                    scheme={{ ...scheme, scheme_id: scheme.id }}
                  />
                ))}
              </div>
            )}
          </section>
        )}
      </div>
    </PortalShell>
  );
}
