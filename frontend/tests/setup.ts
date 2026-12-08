import "@testing-library/jest-dom";
import { vi } from "vitest";

// Mock next/navigation for component tests
vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    prefetch: vi.fn(),
  }),
  usePathname: () => "/admin",
  useParams: () => ({ slug: "company-incorporation", id: "conv-1" }),
}));

// ResizeObserver polyfill for Recharts in jsdom
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};
