# Abstract snippets for Exercise 4 (extraction from scientific text)

These are **new** papers, not present in the seed graph or the CSV. The job is to
prompt an LLM to extract entities and relationships as candidate triples, then
**validate** them against the ontology before loading.

Watch for two things the exercise is designed to expose:

1. **Citation reconciliation.** Abstract 1 cites "the 2011 renormalization
   framework". An LLM cannot know that this is `sch:p_tn2011`. Extraction should
   *propose* a citation; a human or a lookup step *resolves* it to the real URI.
2. **A hallucination trap.** Abstract 3 names tensor networks only to say it does
   **not** use them. A careless extractor will assert `usesMethod tensor networks`.
   Catching this is the point.

---

## Abstract 1

**Tensor-network layers for scalable neural quantum states**
K. Nair, E. Hollis — *Proceedings of ML in the Physical Sciences*, 2023.
Subfield: Machine Learning.

> Representing many-body wavefunctions with neural networks has become a standard
> tool, yet expressivity remains limited for strongly correlated systems. We build
> directly on the tensor network renormalization framework introduced in 2011,
> embedding contracted tensor layers inside a standard autodiff stack. On frustrated
> spin benchmarks our architecture matches variational Monte Carlo baselines while
> scaling to larger lattices. The approach imports tensor-network machinery into a
> mainstream machine-learning pipeline.

*(Note for facilitators: E. Hollis already exists in the seed graph as a member of
the Condensed Matter Theory Lab. Naive extraction will mint a **second** Hollis
node — a clean entity-resolution talking point.)*

---

## Abstract 2

**Denoising diffusion priors for scientific inverse problems**
A. Fernandes — *Journal of Computational Methods*, 2022.
Subfield: Machine Learning.

> Inverse problems in the sciences are chronically ill-posed. We introduce a
> denoising diffusion prior that can be trained once and reused across reconstruction
> tasks without retraining. We show the method recovers sharp structure from noisy,
> undersampled measurements and provides calibrated uncertainty. This is, to our
> knowledge, the first use of denoising diffusion models as a general-purpose prior
> for this problem class.

---

## Abstract 3

**Posterior sampling for cosmic microwave background map reconstruction**
L. Moreau — *Cosmology Letters*, 2024.
Subfield: Cosmology.

> Reconstructing full-sky CMB maps from masked, noisy observations is a
> high-dimensional Bayesian problem. We adapt the denoising diffusion prior of
> Fernandes (2022) to sample from the posterior over sky maps. Unlike tensor-network
> approaches, which become unwieldy at this resolution, our diffusion-based sampler
> scales to megapixel maps and yields well-calibrated posterior draws. The result
> carries a machine-learning method into a core cosmology workflow.
