/**
 * Vitest setup: load the public stylesheet so the Tailwind v4 pipeline and
 * the token theme are compiled during the test run (CSS errors fail tests).
 */
import '../src/styles.css'
