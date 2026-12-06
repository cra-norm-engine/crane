// CRANE — CRA Norm Engine
// Copyright (C) 2026 Ali Mohammad Hosseini
// SPDX-License-Identifier: AGPL-3.0-or-later
// This file is part of CRANE, free software under the GNU AGPL v3.0 or later.
// See <https://www.gnu.org/licenses/>.

import { Storage } from "happy-dom"
import { createPinia, setActivePinia } from "pinia"
import { beforeEach, vi } from "vitest"

beforeEach(() => {
  setActivePinia(createPinia())
  // Use browser storage in tests rather than Node's optional native Web Storage.
  vi.stubGlobal("localStorage", new Storage())
})

// Mock window.matchMedia for components that use dark mode detection
Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: vi.fn().mockImplementation((query) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
})
