# SPDX-License-Identifier: Apache-2.0
"""SomaFarm — multi-farm, multi-user crop lifecycle console.

Farms are `directory.Organization` (kind=farm); users are linked to farms via
`FarmMembership` roles (owner/manager/worker/viewer). A `Crop` is the season
record on a field block; every activity (fertilize, irrigate, spray, harvest)
writes a real CTE event through the traceability core, feeding the TrustQR
journey and the hash chain.
"""
