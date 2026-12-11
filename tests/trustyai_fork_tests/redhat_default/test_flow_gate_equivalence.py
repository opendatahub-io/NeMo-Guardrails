# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Fork-only Red Hat presets exercised through the shared engine test harness."""

import pytest

from nemoguardrails.manifests import all_rail_manifests, normalize_configured_surface_name
from tests import test_runtime_flow_gate_equivalence as equivalence

SPECS = [
    equivalence.RailSpec(
        name=f"red_hat_default_{preset}_{direction}",
        flow=f"red hat default {preset.replace('_', ' ')} check {direction}",
        direction=direction,
        action=f"red_hat_default_{preset}_check_{direction}",
    )
    for preset in ("prompt_injection", "safety")
    for direction in ("input", "output", "retrieval")
]

FIXTURES = [
    case
    for spec in SPECS
    for case in (
        equivalence._output_var_transform_cases(
            spec,
            output_var="relevant_chunks",
            original_value=equivalence.RELEVANT_CHUNKS,
            transformed_value="",
        )
        if spec.direction == "retrieval"
        else equivalence._rail_outcome_cases(spec, include_exception_case=True)
    )
]
IORAILS_FIXTURES = [case for case in FIXTURES if case.spec.direction != "retrieval"]


def test_manifest_surfaces_have_flow_gate_equivalence_coverage():
    manifest = all_rail_manifests()["red_hat_classifier"]
    declared = {(surface.direction.value, surface.name) for surface in manifest.surfaces}
    covered = {(case.spec.direction, normalize_configured_surface_name(case.spec.flow)) for case in FIXTURES}

    assert len(declared) == 6
    assert declared == covered
    for surface in manifest.surfaces:
        spec = next(spec for spec in SPECS if spec.flow == surface.name)
        assert surface.action.name == spec.action
        assert equivalence._is_iorails_enabled(spec) is (spec.direction != "retrieval")


@pytest.mark.parametrize("case", FIXTURES, ids=[case.case_id for case in FIXTURES])
def test_runtime_flow_gate_matches_rail_outcome(case: equivalence.FlowEquivalenceCase):
    equivalence.test_runtime_flow_gate_matches_rail_outcome(case)


@pytest.mark.asyncio
@pytest.mark.parametrize("case", [equivalence._iorails_case_param(case) for case in IORAILS_FIXTURES])
async def test_iorails_flow_gate_matches_rail_outcome(case: equivalence.FlowEquivalenceCase):
    await equivalence.test_iorails_flow_gate_matches_rail_outcome(case)
