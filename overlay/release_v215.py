"""Verify pinned competition runtime + FT3 epoch 2; stage without evaluation data.
Only run with actual FTReady and prepared local assets. This is not a downloader.
"""
import argparse,hashlib,json,shutil,sys,subprocess
from pathlib import Path
RUNTIME_MANIFEST_SHA='f16b2546d0ae042f66c7feebad3752f13d4d12570355afc1715ea8da26687e23'
ADAPTER_SHA='995d176cd7c6e04fabb8b49c77d76a02d5bb29d735553b7b318a9cb1b2f485cf'
OVERLAY=Path(__file__).resolve().parent
# Only inference code and KB records. No tests, benchmark inputs, audit predictions, training data.
PRODUCTION_FILES=(
    'fullbook/compiler/adaptive_semantic.py',
    'fullbook/compiler/semantic_linking.py',
    'fullbook/compiler/semantic_evidence.py',
    'fullbook/compiler/universal_ir.py',
    'fullbook/compiler/universal_knowledge.py',
    'fullbook/compiler/universal_reasoner.py',
    'fullbook/compiler/universal_shadow.py',

    'fullbook/contract_reference.py',
    'fullbook/compiler/contract.py',
    'fullbook/compiler/guarded.py',
    'fullbook/compiler/planner.py',
    'fullbook/compiler/compact_planner.py',
    'fullbook/compiler/neural_verifier.py',
    'fullbook/compiler/all_experts.py',
    'fullbook/compiler/expert_evidence.py',
    'fullbook/compiler/reader_proof.py','fullbook/compiler/semantic_claim.py',
    'fullbook/compiler/plan_selection.py',
    'fullbook/compiler/typed_graphs.py',
    'fullbook/compiler/semantic.py',
    'fullbook/compiler/scopes.py',
    'fullbook/compiler/protocol_specs.py',
    'fullbook/v226/activation_policy.json',
    'fullbook/v226/compiler_policy.json',
    'fullbook/v226/constraints.json',
    'fullbook/v226/core_contract_manifest.json',
    'fullbook/v226/diagram_assets.json',
    'fullbook/v226/fact_index.json',
    'fullbook/v226/facts.json',
    'fullbook/v226/formulas.json',
    'fullbook/v226/graph_adapters.json',
    'fullbook/v226/graph_operations.json',
    'fullbook/v226/graph_plans.json',
    'fullbook/v226/id_map.json',
    'fullbook/v226/p129_figure_recheck.png',
    'fullbook/v226/p87_glyph_recheck.png',
    'fullbook/v226/quantity_kinds.json',
    'fullbook/v226/relationships.json',
    'fullbook/v226/retrieval.json',
    'fullbook/v226/schemas/activation_policy.schema.json',
    'fullbook/v226/schemas/compiler_policy.schema.json',
    'fullbook/v226/schemas/constraints.schema.json',
    'fullbook/v226/schemas/diagram_assets.schema.json',
    'fullbook/v226/schemas/fact_index.schema.json',
    'fullbook/v226/schemas/facts.schema.json',
    'fullbook/v226/schemas/formulas.schema.json',
    'fullbook/v226/schemas/graph_adapters.schema.json',
    'fullbook/v226/schemas/graph_operations.schema.json',
    'fullbook/v226/schemas/graph_plans.schema.json',
    'fullbook/v226/schemas/id_map.schema.json',
    'fullbook/v226/schemas/quantity_kinds.schema.json',
    'fullbook/v226/schemas/relationships.schema.json',
    'fullbook/v226/schemas/retrieval.schema.json',
    'fullbook/v226/schemas/source_reaudit.schema.json',
    'fullbook/v226/schemas/table_cells.schema.json',
    'fullbook/v226/schemas/table_index.schema.json',
    'fullbook/v226/schemas/units.schema.json',
    'fullbook/v226/source_reaudit.json',
    'fullbook/v226/table_cells.json',
    'fullbook/v226/table_index.json',
    'fullbook/v226/units.json',
    'fullbook/v226/validation_report.json',
    'fullbook/compiler/__init__.py',
    'fullbook/compiler/constraints.py',
    'fullbook/compiler/graph.py',
    'fullbook/compiler/ir.py',
    'fullbook/compiler/knowledge.py',
    'fullbook/compiler/matching.py',
    'fullbook/compiler/recognition.py',
    'fullbook/compiler/registry.py',
    'fullbook/compiler/runtime.py',
    'fullbook/compiler/text_reasoning.py',
    'fullbook/compiler/text_parity_proof.py',
    'fullbook/compiler/text_claims.py',
    'fullbook/compiler/choice_funnel.py',
    'fullbook/compiler/text_semantic.py',
    'fullbook/compiler/symbolic.py',
    'fullbook/compiler/units.py',
    'knowledge_engine.py','knowledge.json','v29_overlay.py','calc_v210.py','v210_overlay.py',
    'verified_formulas.json','verified_facts.json','symbol_registry.json','calc_v211.py','advanced_formula_kb.json','v211_overlay.py',
    'calc_v212.py','v212_overlay.py','calc_v213.py','v213_overlay.py','competition_v213.py','knowledge_v214.py','calc_v214.py','facts_v214.json','v214_overlay.py',
    'calc_formula_review.py','reviewed_formulas.json','formula_review_123.json','v214_review_overlay.py',
    'v215_overlay.py','parameter_audit.py','competition_v215.py','quick_v215.py','release_v215.py','start_v215.sh','sample_parser.py','reliability_v224.py','calc_v224.py','fieldbus_v225.py','canonical_v2253.py','timing_v2253.py',
    'fullbook/__init__.py',
    'fullbook/bridge.py',
    'fullbook/coverage_report.json',
    'fullbook/diagram_inventory.json',
    'fullbook/fact_bank.json',
    'fullbook/fact_candidates.jsonl',
    'fullbook/formula_engine.py',
    'fullbook/formula_graph_plans.json',
    'fullbook/formula_inventory.json',
    'fullbook/formula_registry.json',
    'fullbook/graph.py',
    'fullbook/handoff_provenance.json',
    'fullbook/inventory_index.csv',
    'fullbook/knowledge_api.py',
    'fullbook/page_inventory.json',
    'fullbook/protocol_bank.json',
    'fullbook/review_issues.json',
    'fullbook/rule_bank.json',
    'fullbook/rule_inventory.jsonl',
    'fullbook/source_blocks.jsonl',
    'fullbook/table_inventory.json',
    'fullbook/typed_routes.py',
    'fullbook/block_math_coverage.jsonl',
    'fullbook/inline_math_inventory.json',
    'fullbook/table_cell_audit.jsonl',
    'fullbook/table_corrections.json',
    'fullbook/table_numeric_reference.json',
    'fullbook/evidence_pages/pdf_100.png',
    'fullbook/evidence_pages/pdf_101.png',
    'fullbook/evidence_pages/pdf_102.png',
    'fullbook/evidence_pages/pdf_105.png',
    'fullbook/evidence_pages/pdf_106.png',
    'fullbook/evidence_pages/pdf_107.png',
    'fullbook/evidence_pages/pdf_108.png',
    'fullbook/evidence_pages/pdf_109.png',
    'fullbook/evidence_pages/pdf_110.png',
    'fullbook/evidence_pages/pdf_111.png',
    'fullbook/evidence_pages/pdf_112.png',
    'fullbook/evidence_pages/pdf_113.png',
    'fullbook/evidence_pages/pdf_114.png',
    'fullbook/evidence_pages/pdf_115.png',
    'fullbook/evidence_pages/pdf_117.png',
    'fullbook/evidence_pages/pdf_118.png',
    'fullbook/evidence_pages/pdf_119.png',
    'fullbook/evidence_pages/pdf_120.png',
    'fullbook/evidence_pages/pdf_122.png',
    'fullbook/evidence_pages/pdf_123.png',
    'fullbook/evidence_pages/pdf_124.png',
    'fullbook/evidence_pages/pdf_125.png',
    'fullbook/evidence_pages/pdf_126.png',
    'fullbook/evidence_pages/pdf_132.png',
    'fullbook/evidence_pages/pdf_133.png',
    'fullbook/evidence_pages/pdf_141.png',
    'fullbook/evidence_pages/pdf_142.png',
    'fullbook/evidence_pages/pdf_143.png',
    'fullbook/evidence_pages/pdf_144.png',
    'fullbook/evidence_pages/pdf_150.png',
    'fullbook/evidence_pages/pdf_151.png',
    'fullbook/evidence_pages/pdf_152.png',
    'fullbook/evidence_pages/pdf_153.png',
    'fullbook/evidence_pages/pdf_155.png',
    'fullbook/evidence_pages/pdf_156.png',
    'fullbook/evidence_pages/pdf_157.png',
    'fullbook/evidence_pages/pdf_158.png',
    'fullbook/evidence_pages/pdf_161.png',
    'fullbook/evidence_pages/pdf_162.png',
    'fullbook/evidence_pages/pdf_164.png',
    'fullbook/evidence_pages/pdf_165.png',
    'fullbook/evidence_pages/pdf_168.png',
    'fullbook/evidence_pages/pdf_169.png',
    'fullbook/evidence_pages/pdf_171.png',
    'fullbook/evidence_pages/pdf_173.png',
    'fullbook/evidence_pages/pdf_174.png',
    'fullbook/evidence_pages/pdf_178.png',
    'fullbook/evidence_pages/pdf_180.png',
    'fullbook/evidence_pages/pdf_181.png',
    'fullbook/evidence_pages/pdf_182.png',
    'fullbook/evidence_pages/pdf_183.png',
    'fullbook/evidence_pages/pdf_184.png',
    'fullbook/evidence_pages/pdf_185.png',
    'fullbook/evidence_pages/pdf_189.png',
    'fullbook/evidence_pages/pdf_190.png',
    'fullbook/evidence_pages/pdf_193.png',
    'fullbook/evidence_pages/pdf_194.png',
    'fullbook/evidence_pages/pdf_195.png',
    'fullbook/evidence_pages/pdf_199.png',
    'fullbook/evidence_pages/pdf_200.png',
    'fullbook/evidence_pages/pdf_201.png',
    'fullbook/evidence_pages/pdf_202.png',
    'fullbook/evidence_pages/pdf_204.png',
    'fullbook/evidence_pages/pdf_205.png',
    'fullbook/evidence_pages/pdf_210.png',
    'fullbook/evidence_pages/pdf_211.png',
    'fullbook/evidence_pages/pdf_212.png',
    'fullbook/evidence_pages/pdf_213.png',
    'fullbook/evidence_pages/pdf_214.png',
    'fullbook/evidence_pages/pdf_215.png',
    'fullbook/evidence_pages/pdf_219.png',
    'fullbook/evidence_pages/pdf_221.png',
    'fullbook/evidence_pages/pdf_222.png',
    'fullbook/evidence_pages/pdf_223.png',
    'fullbook/evidence_pages/pdf_224.png',
    'fullbook/evidence_pages/pdf_225.png',
    'fullbook/evidence_pages/pdf_226.png',
    'fullbook/evidence_pages/pdf_228.png',
    'fullbook/evidence_pages/pdf_229.png',
    'fullbook/evidence_pages/pdf_23.png',
    'fullbook/evidence_pages/pdf_230.png',
    'fullbook/evidence_pages/pdf_232.png',
    'fullbook/evidence_pages/pdf_233.png',
    'fullbook/evidence_pages/pdf_240.png',
    'fullbook/evidence_pages/pdf_243.png',
    'fullbook/evidence_pages/pdf_244.png',
    'fullbook/evidence_pages/pdf_245.png',
    'fullbook/evidence_pages/pdf_246.png',
    'fullbook/evidence_pages/pdf_248.png',
    'fullbook/evidence_pages/pdf_252.png',
    'fullbook/evidence_pages/pdf_254.png',
    'fullbook/evidence_pages/pdf_255.png',
    'fullbook/evidence_pages/pdf_262.png',
    'fullbook/evidence_pages/pdf_263.png',
    'fullbook/evidence_pages/pdf_265.png',
    'fullbook/evidence_pages/pdf_267.png',
    'fullbook/evidence_pages/pdf_268.png',
    'fullbook/evidence_pages/pdf_27.png',
    'fullbook/evidence_pages/pdf_28.png',
    'fullbook/evidence_pages/pdf_31.png',
    'fullbook/evidence_pages/pdf_33.png',
    'fullbook/evidence_pages/pdf_34.png',
    'fullbook/evidence_pages/pdf_37.png',
    'fullbook/evidence_pages/pdf_49.png',
    'fullbook/evidence_pages/pdf_51.png',
    'fullbook/evidence_pages/pdf_52.png',
    'fullbook/evidence_pages/pdf_55.png',
    'fullbook/evidence_pages/pdf_56.png',
    'fullbook/evidence_pages/pdf_58.png',
    'fullbook/evidence_pages/pdf_59.png',
    'fullbook/evidence_pages/pdf_62.png',
    'fullbook/evidence_pages/pdf_64.png',
    'fullbook/evidence_pages/pdf_68.png',
    'fullbook/evidence_pages/pdf_69.png',
    'fullbook/evidence_pages/pdf_70.png',
    'fullbook/evidence_pages/pdf_71.png',
    'fullbook/evidence_pages/pdf_72.png',
    'fullbook/evidence_pages/pdf_73.png',
    'fullbook/evidence_pages/pdf_74.png',
    'fullbook/evidence_pages/pdf_76.png',
    'fullbook/evidence_pages/pdf_78.png',
    'fullbook/evidence_pages/pdf_79.png',
    'fullbook/evidence_pages/pdf_80.png',
    'fullbook/evidence_pages/pdf_81.png',
    'fullbook/evidence_pages/pdf_82.png',
    'fullbook/evidence_pages/pdf_83.png',
    'fullbook/evidence_pages/pdf_84.png',
    'fullbook/evidence_pages/pdf_85.png',
    'fullbook/evidence_pages/pdf_86.png',
    'fullbook/evidence_pages/pdf_87.png',
    'fullbook/evidence_pages/pdf_88.png',
    'fullbook/evidence_pages/pdf_89.png',
    'fullbook/evidence_pages/pdf_90.png',
    'fullbook/evidence_pages/pdf_91.png',
    'fullbook/evidence_pages/pdf_92.png',
    'fullbook/evidence_pages/pdf_93.png',
    'fullbook/evidence_pages/pdf_94.png',
    'fullbook/evidence_pages/pdf_97.png',
    'fullbook/evidence_pages/pdf_98.png',
    'fullbook/evidence_pages/pdf_99.png',
)

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def check_runtime(root,adapter):
    root=Path(root).resolve();adapter=Path(adapter).resolve();mf=root/'release_manifest.json'
    if sha(mf)!=RUNTIME_MANIFEST_SHA:raise ValueError('Wrong FTReady runtime; use benchmarked runtime')
    manifest=json.loads(mf.read_text())
    for rel,h in manifest.items():
        p=(root/rel).resolve()
        if not p.is_relative_to(root) or not p.is_file() or sha(p)!=h:raise ValueError('Runtime integrity mismatch: '+rel)
        if rel.startswith(('benchmark/','tests/')) and p.suffix not in ('.py','.md','.txt'):raise ValueError('Review runtime evaluation assets before deployment: '+rel)
    for n in ('adapter_model.safetensors','adapter_config.json','ft_metadata.json'):
        if not (adapter/n).is_file():raise ValueError('Missing adapter file '+n)
    meta=json.loads((adapter/'ft_metadata.json').read_text())
    if meta.get('epoch')!=2 or sha(adapter/'adapter_model.safetensors')!=ADAPTER_SHA or meta.get('adapter_sha256')!=ADAPTER_SHA:
        raise ValueError('Wrong adapter, expected measured FT3 epoch 2')
    if sha(adapter/'adapter_config.json')!=meta.get('adapter_config_sha256'):raise ValueError('Adapter config checksum mismatch')
    return manifest

def check_overlay():
    m=json.loads((OVERLAY/'production_manifest.json').read_text())
    if set(m)!=set(PRODUCTION_FILES):raise ValueError('Unexpected production manifest')
    for n,h in m.items():
        if sha(OVERLAY/n)!=h:raise ValueError('Overlay mismatch: '+n)
    return m

def stage(runtime,adapter,dest,with_weights=False,profile='v215_accuracy'):
    if profile not in ('v215_accuracy','v215_balanced','v215_speed','v215_race','v215_tail'):raise ValueError('Choose a validated production profile')
    runtime=Path(runtime).resolve();adapter=Path(adapter).resolve();dest=Path(dest).resolve()
    if dest.exists() or dest.is_relative_to(runtime) or dest.is_relative_to(adapter):raise ValueError('Choose a new destination outside source directories')
    m=check_runtime(runtime,adapter);overlay=check_overlay()
    if with_weights:
        # Full offline assets must already exist. Run real FTReady verifier, not a guessed manifest.
        subprocess.run([sys.executable,str(runtime/'verify_assets.py')],cwd=runtime,check=True)
    dest.mkdir(parents=True);rt=dest/'runtime';ov=dest/'overlay';ad=dest/'epoch_2';rt.mkdir();ov.mkdir();ad.mkdir()
    for rel in [*m,'release_manifest.json']:
        f=rt/rel;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(runtime/rel,f)
    for rel in [*overlay,'production_manifest.json']:
        f=ov/rel;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(OVERLAY/rel,f)
    for rel in ('adapter_model.safetensors','adapter_config.json','ft_metadata.json'):shutil.copy2(adapter/rel,ad/rel)
    if with_weights:
        # Copies the already verified snapshots/indexes; no network or evaluation files.
        for name in ('models','indexes'):shutil.copytree(runtime/name,rt/name)
    (dest/'start.sh').write_text('''#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
exec bash "$ROOT/overlay/start_v215.sh" "$ROOT/runtime" "$ROOT/epoch_2" "${1:-__PROFILE__}" "${@:2}"
'''.replace('__PROFILE__',profile))
    (dest/'DEPLOYMENT.json').write_text(json.dumps({'runtime_manifest_sha256':RUNTIME_MANIFEST_SHA,'adapter_sha256':ADAPTER_SHA,'overlay':overlay,'weights_included':with_weights,'requires_compatible_cuda_python_environment':True,'evaluation_data_included':False,'profile_default':profile},indent=2))
    check_runtime(rt,ad)
    print('Staged:',dest,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--runtime',type=Path,required=True);p.add_argument('--adapter',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--with-weights',action='store_true');p.add_argument('--profile',default='v215_accuracy');a=p.parse_args();stage(a.runtime,a.adapter,a.out,a.with_weights,a.profile)
if __name__=='__main__':main()
