import { ref } from "vue";
import {
  createRouter,
  createWebHistory,
  type RouteLocationNormalizedLoaded,
  type RouteRecordRaw,
} from "vue-router";
import { APP_ROUTE, DocType, LOGIN_ROUTE, type DocTypeName } from "./constants";
import { SETUP_PAGES, type SetupPage } from "./data/setup";
import { canRead, hasAppAccess, isGuest, isLoaded } from "./data/boot";
import { showErrorPage } from "./data/error";

declare module "vue-router" {
  interface RouteMeta {
    doctype?: DocTypeName;
    title?: string;
    /** "blank" renders the page without the sidebar. */
    layout?: "blank";
    /**
     * The page fills the content area and scrolls its own sections.
     */
    fill?: boolean;
    /** Show the route in the sidebar. */
    nav?: { label: string; icon: string; section?: string };
    /** The sidebar item to mark active on a page that has none, by route name. */
    navParent?: string;
    /** A Setup page: the doctype it lists (`pages/setup/index.vue`). */
    setup?: SetupPage;
  }
}

function recordPageRoute(page: SetupPage): RouteRecordRaw {
  return {
    path: `/setup/${page.path}`,
    name: page.name,
    component: () => import("./pages/setup/index.vue"),
    meta: {
      doctype: page.doctype,
      title: page.doctype,
      fill: true,
      setup: page,
      nav: { label: page.doctype, icon: page.icon, section: page.section },
    },
  };
}

const routes: RouteRecordRaw[] = [
  {
    path: "/",
    name: "Home",
    component: () => import("./pages/home/index.vue"),
    meta: { nav: { label: "Home", icon: "lucide-house" } },
  },
  {
    path: "/dashboard",
    name: "Dashboard",
    component: () => import("./pages/dashboard/index.vue"),
    meta: {
      doctype: DocType.JOB_APPLICANT,
      nav: { label: "Dashboard", icon: "lucide-layout-grid" },
    },
  },
  {
    path: "/jobs",
    name: "Jobs",
    component: () => import("./pages/jobs/index.vue"),
    meta: {
      doctype: DocType.JOB_OPENING,
      title: "Jobs",
      fill: true,
      nav: { label: "Jobs", icon: "lucide-inbox" },
    },
  },
  {
    path: "/jobs/:name",
    name: "Job",
    component: () => import("./pages/job/index.vue"),
    meta: {
      doctype: DocType.JOB_OPENING,
      title: "Job",
      fill: true,
      navParent: "Jobs",
    },
  },
  {
    path: "/candidates",
    name: "Candidates",
    component: () => import("./pages/candidates/index.vue"),
    meta: {
      doctype: DocType.JOB_APPLICANT,
      title: "Candidates",
      fill: true,
      nav: { label: "Candidates", icon: "lucide-user-round" },
    },
  },
  {
    path: "/candidates/:name",
    name: "Candidate",
    component: () => import("./pages/candidate/index.vue"),
    meta: {
      doctype: DocType.JOB_APPLICANT,
      title: "Candidate",
      fill: true,
      navParent: "Candidates",
    },
  },
  {
    path: "/calendar",
    name: "Calendar",
    component: () => import("./pages/calendar/index.vue"),
    meta: {
      doctype: DocType.INTERVIEW,
      title: "Calendar",
      fill: true,
      nav: { label: "Calendar", icon: "lucide-calendar" },
    },
  },
  {
    path: "/staffing-plans",
    name: "StaffingPlans",
    component: () => import("./pages/staffing-plans/index.vue"),
    meta: {
      doctype: DocType.STAFFING_PLAN,
      title: DocType.STAFFING_PLAN,
      fill: true,
      nav: {
        label: DocType.STAFFING_PLAN,
        icon: "lucide-clipboard-list",
        section: "Planning",
      },
    },
  },
  {
    path: "/job-pipeline",
    name: "JobPipeline",
    component: () => import("./pages/job-pipeline/index.vue"),
    meta: {
      doctype: DocType.JOB_APPLICANT,
      title: "Job pipeline",
      fill: true,
      nav: {
        label: "Job pipeline",
        icon: "lucide-route",
        section: "Analytics",
      },
    },
  },
  {
    path: "/candidate-source",
    name: "CandidateSource",
    component: () => import("./pages/candidate-source/index.vue"),
    meta: {
      doctype: DocType.JOB_APPLICANT,
      title: "Candidate source",
      fill: true,
      nav: {
        label: "Candidate source",
        icon: "lucide-git-fork",
        section: "Analytics",
      },
    },
  },
  {
    path: "/time-to-hire",
    name: "TimeToHire",
    component: () => import("./pages/time-to-hire/index.vue"),
    meta: {
      doctype: DocType.JOB_APPLICANT,
      title: "Time to hire",
      fill: true,
      nav: {
        label: "Time to hire",
        icon: "lucide-timer",
        section: "Analytics",
      },
    },
  },
  ...SETUP_PAGES.map(recordPageRoute),
  {
    path: "/:path(.*)*",
    name: "NotFound",
    component: () => import("./pages/NotFound.vue"),
    meta: { layout: "blank" },
  },
];

export const router = createRouter({
  history: createWebHistory(APP_ROUTE),
  routes,
});

/** Routes the user can open, for the sidebar. */
export function navRoutes() {
  return routes.filter(
    (route) =>
      route.meta?.nav && (!route.meta.doctype || canRead(route.meta.doctype))
  );
}

/** True while a page change takes longer than ROUTE_SPINNER_DELAY_MS. */
export const routeLoading = ref(false);
const ROUTE_SPINNER_DELAY_MS = 150;
let spinnerTimer: ReturnType<typeof setTimeout> | undefined;

function stopRouteSpinner() {
  clearTimeout(spinnerTimer);
  routeLoading.value = false;
}

router.beforeEach(() => {
  // Wait before showing the spinner, so fast page changes do not flicker.
  clearTimeout(spinnerTimer);
  spinnerTimer = setTimeout(
    () => (routeLoading.value = true),
    ROUTE_SPINNER_DELAY_MS
  );
});
router.afterEach(stopRouteSpinner);

// A failed guard or a page chunk that does not load (for example after a
// deploy) opens the error page.
router.onError((error) => {
  stopRouteSpinner();
  showErrorPage(error);
});

router.beforeEach(() => {
  // The server refused the boot data: App.vue shows No access on every route.
  if (!hasAppAccess()) return true;

  // Only the dev server can get here without boot data: the site is down or
  // the API proxy is missing. Never redirect to login here, that loops.
  if (!isLoaded()) {
    throw new Error("Next Hire could not load its boot data from the site.");
  }

  if (isGuest()) {
    goToLogin();
    return false;
  }

  return true;
});

export function canOpen(route: RouteLocationNormalizedLoaded): boolean {
  const doctype = route.meta.doctype;
  return !doctype || canRead(doctype);
}

function goToLogin() {
  // Use the browser URL, not the route, so the target is never nested twice.
  const { pathname, search } = window.location;
  if (pathname.startsWith(LOGIN_ROUTE)) return;
  window.location.href = `${LOGIN_ROUTE}?redirect-to=${encodeURIComponent(
    pathname + search
  )}`;
}
