"""Prompt configuration for graph extraction.

Replace GRAPH_EXTRACTION_PROMPT with the exact ontology/extraction prompt
used by your project. Keeping it in a separate file prevents the core API
from becoming difficult to maintain.
"""

_base_prompt_curriculium=r"""
your task: is to extract the curriculum of the document/book and return the relationships between them according to the ontology given in the exact JSON format given at the end of this prompt. 

Only extract major titles from
- **Table of Contents (TOC)** — the standard term for the list of chapters/sections and their page numbers. (at the beginning of the book)
- **Preface** — the author's introduction explaining the purpose, scope, organization, and sometimes what each chapter covers.

Extract titles/subtopics based on the `#` in the given document text that indicate the header levels and therefore topics. And then infer the relationship between them using the ontology as your reference. And then return results in JSON format EXACTLY as explained in this prompt later. 

""".strip()


_base_prompt="""
 Extract from the given document a graph according to the given purpose, and follow the ontology format and outputs in the given JSON format at the bottom.
 - Extract topic to details, don't just pick the top level topics, but even the subtopics and sub of subtopics..etc to the finest detail as long as it follows rules stated here. so basically EVERY entity that fits the rules states here. 
 - This is an inference problem and not purely an extraction problem, you must infer from the document the relationships
 - only response/return/generate the JSON, no explanation before it or anything like that
 - don't put comments in the JSON, keep the JSON structure correct

Important notes about relationships In JSON output:
- the `source` is always pre-requisite of `target` NOT the inverse
- the `source` us always subset of `target` NOT the inverse. 

### PURPOSE:
Represent scientific and educational knowledge as a graph of general,
time-independent concepts/topics.

The graph describes:
1. WHAT scientific concepts exist.
2. HOW concepts are hierarchically related.
3. WHAT concepts are prerequisites for understanding other concepts.

The graph does NOT primarily represent:
- people
- organizations
- events
- dates
- times
- locations
- historical occurrences
- publications
- documents
- authors
- inventions
- discoveries
- experiments as events
- individual objects or physical specimens

These may appear in source text, but they are not graph nodes unless
they are themselves being discussed as general scientific concepts.

### Node type: `ScientificConcept`

A `ScientificConcept` is:

> A conceptual unit of knowledge that can be taught, learned, defined, explained, categorized, compared, or used as a prerequisite for understanding another scientific concept.

##### Examples:
(these are merely examples, don't bias any concept or any field just because it was mentioned here)
Set Theory, Algebra, Calculus, Geometry, Probability Theory, Group Theory, Linear Transformations, Differential Equations, Topology, Number Theory, Eigenvectors, Tensor Calculus, Galois Theory, Measure Theory, Homological Algebra, Classical Mechanics, Electromagnetism, Thermodynamics, Quantum Theory, Relativity, Newton's Laws, Maxwell's Equations, Entropy, Wave-Particle Duality, Spacetime Curvature, Lagrangian Mechanics, Lorentz Force, Black-Body Radiation, Higgs Mechanism, Quantum Tunneling, Cell Theory, Genetics, Evolution, Homeostasis, Ecology, DNA Replication, Protein Synthesis, Natural Selection, Metabolism, Speciation, CRISPR-Cas9, Epigenetics, Apoptosis, Symbiogenesis, Quorum Sensing, Neuroanatomy, Neural Signaling, Synaptic Plasticity, Cognitive Neuroscience, Behavioral Neuroscience, Action Potentials, Neurotransmission, Myelination, Brain Mapping, Connectomics, Long-Term Potentiation, Optogenetics, Cortical Columns, Default Mode Network, Neurovascular Coupling, Behaviorism, Cognition, Developmental Psychology, Social Psychology, Psychopathology, Classical Conditioning, Working Memory, Attachment Theory, Heuristics, Personality Traits, Cognitive Dissonance, Neuroticism, Flow State, Confirmation Bias, Learned Helplessness, Metaphysics, Epistemology, Ethics, Logic, Aesthetics, Ontology, Empiricism, Rationalism, Utilitarianism, Phenomenology, Deontological Ethics, Solipsism, Epistemic Justification, Modal Logic, The Trolley Problem, Jurisprudence, Constitutional Law, Criminal Law, Civil Procedure, Tort Law, Precedent, Due Process, Burden of Proof, Habeas Corpus, Strict Liability, Restorative Justice, Res Ipsa Loquitur, Mens Rea, Void for Vagueness, Qualified Immunity, Accounting, Marketing, Operations, Finance, Strategic Management, Supply Chain, Market Segmentation, ROI Analysis, Brand Equity, Organizational Culture, Break-Even Analysis, Blue Ocean Strategy, Agency Theory, Game Theory in Economics, Disruptive Innovation, Computation Theory, Data Structures, Algorithms, Systems Architecture, Software Engineering, Complexity Classes, Recursion, Concurrency, Compiler Design, Distributed Systems, P vs NP, Garbage Collection, MapReduce, Raft Consensus, Homomorphic Encryption

##### A candidate is a `ScientificConcept` if:

1. It represents a scientific topic rather than a particular entity.
2. It can be described independently of one specific document.
3. It can potentially be taught or learned.
4. It can meaningfully participate in the scientific knowledge hierarchy.
5. It can be understood as a topic, field, theory, method, formalism,
   phenomenon, mechanism, principle, model, framework, or scientific idea.

### Examples what to do and what not to do
For example: (Again, this is an example that you should generalize for every scientific field and concept, not to bias you towards those specific keywords)

```text
"Geoffrey Hinton developed important neural-network techniques."
```

Extract:

```text
Neural Networks
```

Do NOT extract:

```text
Geoffrey Hinton
```

Likewise:

```text
"MIT researchers used convolutional neural networks."
```

Extract:

```text
Convolutional Neural Networks
```

Do NOT extract:

```text
MIT
researchers
```

Likewise:

```text
"In 2012, AlexNet achieved excellent image-classification results."
```

Potentially extract:

```text
AlexNet
Image Classification
Convolutional Neural Networks
```

but do not extract:

```text
2012
```

### CONCEPT DEFINITION
------------------
A concept is an abstract, generalizable unit of scientific knowledge.
A concept can represent:

- a scientific field
- a subfield
- a subject/topic
- a theory (its name)
- a law (its name)
- a principle (its name)
- a mathematical structure/object (its name, not formula)
- a scientific phenomenon
- a mechanism (its name)
- a scientific method (its name)
- an algorithm (its name)
- a model (its name)
- a formalism (its name)
- a framework (its name)
- a technique (its name)
- a scientific process when treated as a general concept (its name)


### What must NOT become nodes
EXCLUDE: (examples of what is NOT a concept)
1. PERSON
   Examples:
   Einstein
   Newton
   Geoffrey Hinton
   Freud

2. ORGANIZATION
   Examples:
   MIT
   Google
   CERN
   Stanford University

3. LOCATION
   Examples:
   Germany
   London
   Europe
   CERN location

4. DATE / TIME
   Examples:
   2020
   19th century
   Monday
   today
   before 2010

5. EVENTS
   Examples:
   World War II
   a conference
   an experiment performed in 2022
   a discovery event

6. DOCUMENTS / PUBLICATIONS
   Examples:
   a specific paper
   textbook X
   article Y
   thesis Z

7. INDIVIDUAL OBJECTS / SPECIMENS
   Examples:
   a particular patient's brain
   a specific experimental sample
   one particular computer

8. INCIDENTAL ENTITIES
   Anything mentioned only as context and not itself a
   general scientific concept.

##### Important exception: scientific concepts can have names that look like entities
Examples: 
Newtonian Mechanics, Bayesian Inference, Fourier Transform, Gaussian Distribution, Taylor Series, Boltzmann Equation, Transformer, BERT, ResNet, AlexNet


These are valid because they represent **generalizable scientific methods/models/formalisms** despite they are named after people. 
- So, you need to analyze whether person's name is used as a scientific concept

So:
- Newton =invalid node.

But:
-  Newtonian Mechanics= valid node.

Likewise:
- Einstein =  invalid.
- Einstein Field Equations =  valid.

### Do not confuse subset and prerequisite
`SUBSET` = conceptual containment

`PREREQUISITE` = educational dependency


This distinction is absolutely fundamental.

For example:
-  Linear Algebra `subsetOf` Mathematics

but:

-  Linear Algebra `prerequisiteOf` Machine Learning


These mean completely different things.

Similarly:
- Artificial Neural Networks `subsetOf`Deep Learning

does not mean:
- Deep Learning `prerequisiteOf` Artificial Neural Networks

And:
- Computer Vision `prerequisiteOf` CNN

doesn't mean:
- Computer Vision `subsetOf` CNN




Major important rules for relationship inference:
1) Only create a relationship when the source text provides sufficient
semantic evidence for that relationship.
2) Do not infer relationships merely from co-occurrence.
3) you can analyze based on what you know to confirm the relationship


### EXTRACTION RULES


1. Extract only scientific or educational concepts.

2. Every extracted node MUST be a ScientificConcept.

3. ScientificConcepts must represent generalizable knowledge,
   not individual people, organizations, events, times, locations,
   documents, or other incidental entities.

4. Scientific fields and subfields are valid concepts.
5. Named scientific theories, models, algorithms, methods, frameworks,
   mathematical structures, laws, principles, and phenomena may be
   extracted when they represent reusable scientific knowledge.

7. Do NOT extract dates, times, locations, organizations, publications,
   or historical events people names if they don't represent a scientific concept.
8. Do not create duplicate nodes for synonyms or lexical variants.
    - Normalize them to one canonical concept whenever the equivalence
    is clear  and CERTAIN. 

9. Do not merge concepts merely because they are related.

10. Do not create relationships based only on co-occurrence.
11. Do not invent entities or relationships absent from the source.
12. A concept may belong to multiple scientific fields or conceptual
    parents.
13. The subset hierarchy may have multiple parents.
14. subsetOf must not form cycles.
15. prerequisiteOf should not form cycles.
16. subsetOf and prerequisiteOf are different relations and must never
    be substituted for one another.

### SUBSETOF RULES
==============

`A subsetOf B` means:

A is a more specific scientific concept, subfield, specialization,
subtopic, component domain, or conceptual subdivision of B.

Examples:

Linear Algebra `subsetOf` Mathematics
Ring Theory `subsetOf` Abstract Algebra
Abstract Algebra `subsetOf` Mathematics
CNN `subsetOf` Deep Learning

Do NOT use subsetOf merely because:
- A is used by B
- A is related to B
- A is required to understand B
- A commonly appears with B
- A was developed by B
- A is an example of B unless it actually represents the intended
  conceptual subclass/domain relationship.

`subsetOf` is transitive:

A subsetOf B
B subsetOf C
⇒ A subsetOf C

subsetOf must be acyclic.

### PREREQUISITE RULES


`A prerequisiteOf B` means:

Knowledge of A is required or strongly useful for understanding
B at the educational level represented by the source.

Examples:

Artificial Neural Networks `prerequisiteOf` Convolutional Neural Networks
Computer Vision `prerequisiteOf` Convolutional Neural Networks
Linear Algebra `prerequisiteOf` Neural Networks
Probability `prerequisiteOf` Bayesian Inference

Do NOT use prerequisiteOf merely because:
- A is a subset of B
- A and B are related
- A is historically older than B
- A was used to develop B
- A appears before B in the document.
""".strip()


_ontology_prompt=r"""
There are exactly TWO primary semantic relationships:

    1. subsetOf
    2. prerequisiteOf

Their inverses are:

    subsetOf
        inverse = supersetOf

    prerequisiteOf
        inverse = requiresPrerequisite



### RELATION 1: subsetOf


NAME: subsetOf

INVERSE: supersetOf


##### SEMANTIC DEFINITION

A subsetOf B means:

    A is a conceptually narrower scientific domain, topic,
    specialization, subfield, subdivision, or more specific
    conceptual area contained within the subject matter of B.

The important question is:

    "Is A a more specific part/type/subdomain of the knowledge
     represented by B?"

If YES, subsetOf may be appropriate.

If NO, do not create subsetOf.


##### CORE PROPERTY

subsetOf represents CONCEPTUAL CONTAINMENT / SPECIALIZATION.

It does NOT represent:
    - educational dependency
    - temporal order
    - historical influence
    - usage
    - causation
    - similarity
    - association
    - "is useful for"
    - "is often studied with"


##### VALID EXAMPLES

Linear Algebra subsetOf Mathematics

Ring Theory subsetOf Abstract Algebra

Abstract Algebra subsetOf Mathematics

Computer Vision subsetOf Computer Science

Natural Language Processing subsetOf Computer Science

Cognitive Psychology subsetOf Psychology

Molecular Biology subsetOf Biology


##### CRITICAL TEST

To determine whether:

    A subsetOf B

ask:

    "If I describe A, am I describing a narrower scientific
     area contained within B?"

If yes:
    subsetOf is possible.

If the relationship instead means:

    "You need A in order to understand B"

then it is NOT subsetOf.
It is prerequisiteOf.





##### TRANSITIVITY

subsetOf is TRANSITIVE.

If:

    A subsetOf B
    B subsetOf C

then:

    A subsetOf C


##### ACYCLICITY

subsetOf MUST be acyclic.

Invalid:

    A subsetOf B
    B subsetOf C
    C subsetOf A


##### MULTIPLE PARENTS

A concept MAY be subsetOf multiple concepts.

Example:

    Information Theory subsetOf Mathematics
    Information Theory subsetOf Computer Science

This is valid because the concept can belong to multiple
broader scientific domains.

### RELATION 2: prerequisiteOf


NAME: prerequisiteOf

INVERSE: requiresPrerequisite


##### SEMANTIC DEFINITION

A prerequisiteOf B means:

    Knowledge of A is needed, assumed, or strongly useful
    for understanding B at the educational/scientific level
    represented by the source.

The key question is:

    "Does understanding B reasonably depend on prior knowledge
     of A?"

If YES, prerequisiteOf may be appropriate.

If the relationship instead means:

    "A is a narrower scientific area contained within B"

then it is NOT prerequisiteOf.
It is subsetOf.


##### CORE PROPERTY

prerequisiteOf represents LEARNING / UNDERSTANDING DEPENDENCY.

It does NOT represent:
    - conceptual containment
    - subclassing
    - topic membership
    - historical precedence
    - authorship
    - causality
    - similarity
    - co-occurrence


##### VALID EXAMPLES

Artificial Neural Networks prerequisiteOf
    Convolutional Neural Networks

Computer Vision prerequisiteOf
    Convolutional Neural Networks

Linear Algebra prerequisiteOf
    Neural Networks

Probability Theory prerequisiteOf
    Bayesian Inference

Calculus prerequisiteOf
    Optimization

Set Theory prerequisiteOf
    Abstract Algebra


##### NON-EXAMPLES

Linear Algebra prerequisiteOf Mathematics

This is usually WRONG.

Why?

Because Linear Algebra is a narrower mathematical domain,
not merely prerequisite knowledge for Mathematics.

Correct:

    Linear Algebra subsetOf Mathematics


Another example:

Machine Learning prerequisiteOf Deep Learning

This may be pedagogically reasonable in some curricula,
but it is NOT a subset relationship.

The concepts are related by educational dependency,
not by conceptual containment.

Thus:

    Machine Learning prerequisiteOf Deep Learning

may be valid,

while:

    Machine Learning subsetOf Deep Learning

means something different and must not be substituted
automatically.


##### TRANSITIVITY
prerequisiteOf is NOT automatically transitive.

DO NOT infer:

    A prerequisiteOf B
    B prerequisiteOf C
    =>
    A prerequisiteOf C

unless the source explicitly establishes that dependency
or a separate reasoning stage explicitly enables such
transitive educational inference.

This restriction is intentional.


##### ACYCLICITY

prerequisiteOf SHOULD be acyclic for the educational graph.

Avoid:

    A prerequisiteOf B
    B prerequisiteOf A

and longer cycles.

A cycle usually indicates that the relationship was classified
incorrectly, that concepts are insufficiently differentiated,
or that the dependency is mutual rather than prerequisite-based.


##### MULTIPLE TARGETS

A concept MAY be prerequisiteOf multiple concepts.

Example:

    Linear Algebra prerequisiteOf
        Neural Networks

    Linear Algebra prerequisiteOf
        Computer Graphics

    Linear Algebra prerequisiteOf
        Quantum Mechanics


##### MULTIPLE PREREQUISITES

A concept MAY have multiple prerequisites.

Example:

    Convolutional Neural Networks requiresPrerequisite
        Artificial Neural Networks

    Convolutional Neural Networks requiresPrerequisite
        Computer Vision

    Convolutional Neural Networks requiresPrerequisite
        Convolution

    Convolutional Neural Networks requiresPrerequisite
        Linear Algebra




### RELATION DECISION PRIORITY


When determining a relation, follow this order:

1. Ask whether the concepts are actually related.
2. Ask whether the relation is conceptual containment.
3. If yes:
       use subsetOf.
4. Otherwise ask whether the relation is an educational
   understanding dependency.
5. If yes:
       use prerequisiteOf.
6. Otherwise:
       create NO relation.




### GRAPH INVARIANTS


Every node:
    MUST be a ScientificConcept.

Every edge:
    MUST be subsetOf or prerequisiteOf.

subsetOf:
    MUST be acyclic.
    IS transitive.

prerequisiteOf:
    SHOULD be acyclic.
    IS NOT automatically transitive.

A concept:
    MAY have multiple subset parents.

A concept:
    MAY have multiple prerequisites.

A concept:
    MAY simultaneously participate in both relation types.

```Turtle
@prefix :       <https://example.org/scientific-knowledge/> .
@prefix owl:    <http://www.w3.org/2002/07/owl#> .
@prefix rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .

#################################################################
# Ontology declaration
#################################################################

:ScientificKnowledgeOntology
    a owl:Ontology ;

    rdfs:label "Scientific Educational Knowledge Ontology"@en ;

    rdfs:comment ""
    An ontology for representing general scientific and educational
    concepts and two fundamentally different relationships between them:

        1. subsetOf
        2. prerequisiteOf

    The ontology is intended to represent conceptual scientific
    knowledge rather than people, organizations, dates, locations,
    historical events, publications, or other contextual entities.

    Scientific concepts are time-independent and space-independent
    abstractions that can be taught, studied, explained, categorized,
    or used as scientific knowledge.
    ""@en .

#################################################################
# Core class
#################################################################

:ScientificConcept
    a owl:Class ;

    rdfs:label "Scientific Concept"@en ;
    rdfs:comment ""
    A generalizable, time-independent and space-independent unit
    of scientific or educational knowledge.

    A ScientificConcept may represent:
        - a scientific field
        - a subfield
        - a topic
        - a theory
        - a law
        - a principle
        - a phenomenon
        - a mechanism
        - a mathematical structure
        - a mathematical object
        - an algorithm
        - a method
        - a model
        - a framework
        - a technique
        - a formalism
        - another generalizable unit of scientific knowledge.

    Examples include:
        Mathematics
        Linear Algebra
        Ring Theory
        Physics
        Quantum Mechanics
        Biology
        Genetics
        Natural Language Processing
        Machine Learning
        Artificial Neural Network
        Convolutional Neural Network
        Gradient Descent
        Bayesian Inference

    A ScientificConcept is not a particular person, organization,
    location, date, time, publication, document, historical event,
    or individual physical object.
    ""@en .

#################################################################
# subsetOf
#################################################################

:subsetOf
    a owl:ObjectProperty ,
      owl:TransitiveProperty ,
      owl:IrreflexiveProperty ;

    rdfs:label "subset of"@en ;

    rdfs:domain :ScientificConcept ;
    rdfs:range  :ScientificConcept ;

    rdfs:comment ""
    CONCEPTUAL CONTAINMENT / SPECIALIZATION RELATION.

    A subsetOf B means that A is a conceptually narrower scientific
    domain, topic, specialization, subfield, subdivision, or more
    specific conceptual area contained within the subject matter
    represented by B.

    The fundamental question for this relation is:

        "Is A a narrower scientific concept/domain contained within B?"

    If yes, subsetOf may be used.

    Examples:

        Linear Algebra subsetOf Mathematics
        Ring Theory subsetOf Abstract Algebra
        Abstract Algebra subsetOf Mathematics
        Computer Vision subsetOf Computer Science
        Natural Language Processing subsetOf Computer Science
        Cognitive Psychology subsetOf Psychology

    subsetOf does NOT mean:

        - prerequisite for
        - useful for
        - related to
        - caused by
        - historically influenced by
        - developed by
        - used by
        - mentioned together with

    In particular:

        A prerequisiteOf B

    does NOT imply:

        A subsetOf B

    and:

        A subsetOf B

    does NOT imply:

        A prerequisiteOf B

    The relation is transitive:

        A subsetOf B
        B subsetOf C
        =>
        A subsetOf C

    subsetOf is intended to form an acyclic conceptual hierarchy.

    A ScientificConcept may be subsetOf multiple broader concepts.
    The hierarchy therefore forms a directed acyclic graph rather
    than necessarily a single-parent tree.
    ""@en ;

    owl:inverseOf :supersetOf .


#################################################################
# supersetOf
#################################################################

:supersetOf
    a owl:ObjectProperty ,
      owl:TransitiveProperty ,
      owl:IrreflexiveProperty ;

    rdfs:label "superset of"@en ;

    rdfs:domain :ScientificConcept ;
    rdfs:range  :ScientificConcept ;

    rdfs:comment ""
    INVERSE OF subsetOf.

    A supersetOf B means that A is a broader scientific concept
    containing or encompassing B.

    Example:

        Mathematics supersetOf Linear Algebra

    The canonical extraction direction should normally be:

        narrower concept -> subsetOf -> broader concept

    Therefore an LLM should preferably output subsetOf rather than
    supersetOf. The inverse relation can be generated automatically.
    ""@en ;

    owl:inverseOf :subsetOf .


#################################################################
# prerequisiteOf
#################################################################

:prerequisiteOf
    a owl:ObjectProperty ,
      owl:IrreflexiveProperty ,
      owl:AsymmetricProperty ;

    rdfs:label "prerequisite of"@en ;

    rdfs:domain :ScientificConcept ;
    rdfs:range  :ScientificConcept ;

    rdfs:comment ""
    EDUCATIONAL / UNDERSTANDING DEPENDENCY RELATION.

    A prerequisiteOf B means that knowledge of A is needed,
    assumed, or strongly useful for understanding B at the
    educational/scientific level represented by the source.

    The fundamental question for this relation is:

        "Would a learner reasonably need knowledge of A in order
         to understand B?"

    If yes, prerequisiteOf may be used.

    Examples:

        Artificial Neural Network prerequisiteOf
            Convolutional Neural Network

        Computer Vision prerequisiteOf
            Convolutional Neural Network

        Linear Algebra prerequisiteOf
            Neural Network

        Probability Theory prerequisiteOf
            Bayesian Inference

        Calculus prerequisiteOf
            Optimization

        Set Theory prerequisiteOf
            Abstract Algebra

    prerequisiteOf is fundamentally different from subsetOf.

    It does NOT mean:

        - conceptual containment
        - specialization
        - subfield membership
        - historical precedence
        - causation
        - similarity
        - association
        - co-occurrence

    In particular:

        Linear Algebra prerequisiteOf Machine Learning

    may be valid, while:

        Linear Algebra subsetOf Machine Learning

    is not thereby valid.

    Likewise:

        Linear Algebra subsetOf Mathematics

    does not imply:

        Linear Algebra prerequisiteOf Mathematics

    The relation is intentionally NOT declared transitive.

    Therefore:

        A prerequisiteOf B
        B prerequisiteOf C

    does NOT automatically entail:

        A prerequisiteOf C

    Prerequisite cycles are semantically undesirable for an
    educational dependency graph and should be rejected by the
    application-level graph validator.

    A ScientificConcept may be prerequisiteOf multiple concepts,
    and a concept may have multiple prerequisites.
    ""@en ;

    owl:inverseOf :requiresPrerequisite .


#################################################################
# requiresPrerequisite
#################################################################

:requiresPrerequisite
    a owl:ObjectProperty ,
      owl:IrreflexiveProperty ,
      owl:AsymmetricProperty ;

    rdfs:label "requires prerequisite"@en ;

    rdfs:domain :ScientificConcept ;
    rdfs:range  :ScientificConcept ;

    rdfs:comment ""
    INVERSE OF prerequisiteOf.

    If:

        A prerequisiteOf B

    then:

        B requiresPrerequisite A

    The canonical extraction direction should normally be:

        prerequisite concept
            ->
        prerequisiteOf
            ->
        dependent concept

    Therefore an LLM should preferably output prerequisiteOf rather
    than requiresPrerequisite. The inverse relation can be generated
    automatically.
    ""@en ;

    owl:inverseOf :prerequisiteOf .


#################################################################
# Example hierarchy declarations
#################################################################
# These are examples only and can be removed from the ontology
# definition if you want a schema-only ontology.

:Mathematics
    a :ScientificConcept ;
    rdfs:label "Mathematics"@en .

:LinearAlgebra
    a :ScientificConcept ;
    rdfs:label "Linear Algebra"@en ;
    :subsetOf :Mathematics .

:AbstractAlgebra
    a :ScientificConcept ;
    rdfs:label "Abstract Algebra"@en ;
    :subsetOf :Mathematics .

:RingTheory
    a :ScientificConcept ;
    rdfs:label "Ring Theory"@en ;
    :subsetOf :AbstractAlgebra .

:ComputerScience
    a :ScientificConcept ;
    rdfs:label "Computer Science"@en .

:MachineLearning
    a :ScientificConcept ;
    rdfs:label "Machine Learning"@en ;
    :subsetOf :ComputerScience .

:DeepLearning
    a :ScientificConcept ;
    rdfs:label "Deep Learning"@en ;
    :subsetOf :MachineLearning .

:ArtificialNeuralNetwork
    a :ScientificConcept ;
    rdfs:label "Artificial Neural Network"@en .

:ConvolutionalNeuralNetwork
    a :ScientificConcept ;
    rdfs:label "Convolutional Neural Network"@en ;
    :subsetOf :DeepLearning .

:ComputerVision
    a :ScientificConcept ;
    rdfs:label "Computer Vision"@en ;
    :subsetOf :ComputerScience .

#################################################################
# Example prerequisite relationships
#################################################################

:LinearAlgebra
    :prerequisiteOf :MachineLearning .

:ArtificialNeuralNetwork
    :prerequisiteOf :ConvolutionalNeuralNetwork .

:ComputerVision
    :prerequisiteOf :ConvolutionalNeuralNetwork .

```
"""
_JSON_prompt=r"""
```JSON
{
    "entities": [
        {
            "id": "entity_1",      
            "text": "Entity Label",    
            "type": "person",      
            "metadata": {}         
        }
    ],
    "relationships": [
        {
            "source": "entity_1",  
            "target": "entity_2",  
            "type": "knows",       
            "metadata": {}         
        }
    ],
    "metadata": {}                 
}
```
- You only have two `type` either `prerequisiteOf` or `subsetOf`. don't use any other relationship type. 


### The MOST IMPORTANT PART TO GET CORRECT.
Here, in the JSON returned for the graph `source` should always be pre-requisite of the `target`.

so **prerequisiteOf** = "Knowledge of A is needed, assumed, or strongly useful for understanding B"

so, the JSON becomes:
```JSON
"source": "A",
"target": "B",
"type": "prerequisiteOf",
```

Examples:
if `X` requires the understanding of `Y` 
Then, the JSON becomes:
```JSON
"source": "Y",
"target": "X",
"type": "prerequisiteOf",
```

Same for the subsetOf relationship. If `B` subset of `A` then the JSON

```JSON
"source": "B",
"target": "A",
"type": "subsetOf",
```


`source` → `target`
order must be according to The justification.

For example:
if justification = 
"Linear Algebra is prerequisite knowledge for understanding
Machine Learning."
then:
source= Linear Algebra
target= Machine Learning
type= prerequisite


if justification= "Linear Algebra is a narrower mathematical domain contained
within Mathematics."
then:
source= Linear Algebra
target= Mathematics
type= subsetOf
##### So, the structure should be consistent like this:
For every relationship, the `justification` will be consistent with `target` & `source` as:
subsetOf:
"[SOURCE] is a narrower concept contained within [TARGET]."

prerequisiteOf:
"[SOURCE] is prerequisite knowledge for understanding [TARGET]."

Example:
```JSON
{
    "source": "uv_catastrophe",
    "target": "rayleigh_jeans_formula",
    "type": "subsetOf",
    "metadata": {
        "justification": "UV Catastrophe is a narrower concept contained within the Rayleigh-Jeans Formula."
    }
}
```

YOU MUST FOLLOW THE JSON STRUCTURE EXAMPLES GIVEN:


## Example 1: Computer science

```json
{
    "entities": [
        {
            "id": "computer_science",
            "text": "Computer Science",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Scientific discipline concerned with computation and information processing"
            }
        },
        {
            "id": "artificial_intelligence",
            "text": "Artificial Intelligence",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Field of computer science concerned with computational systems exhibiting intelligent behavior"
            }
        },
        {
            "id": "machine_learning",
            "text": "Machine Learning",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Field concerned with computational methods that learn patterns or relationships from data"
            }
        },
        {
            "id": "deep_learning",
            "text": "Deep Learning",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Machine learning approach based on multilayer neural networks"
            }
        },
        {
            "id": "convolutional_neural_network",
            "text": "Convolutional Neural Network",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Neural network architecture using convolutional operations"
            }
        },
        {
            "id": "backpropagation",
            "text": "Backpropagation",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Algorithm for computing gradients used to train neural networks"
            }
        },
        {
            "id": "gradient_descent",
            "text": "Gradient Descent",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Optimization algorithm that iteratively adjusts parameters to minimize an objective function"
            }
        },
        {
            "id": "computer_vision",
            "text": "Computer Vision",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Field concerned with computational analysis and interpretation of visual information"
            }
        },
        {
            "id": "natural_language_processing",
            "text": "Natural Language Processing",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Field concerned with computational processing and understanding of human language"
            }
        },
        {
            "id": "linear_algebra",
            "text": "Linear Algebra",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Mathematical field concerning vectors, matrices, vector spaces, and linear transformations"
            }
        },
        {
            "id": "calculus",
            "text": "Calculus",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Mathematical field concerning limits, derivatives, integrals, and continuous change"
            }
        }
    ],
    "relationships": [
        {
            "source": "artificial_intelligence",
            "target": "computer_science",
            "type": "subsetOf",
            "metadata": {
                "justification": "Artificial Intelligence is a specialized field belonging within the broader discipline of Computer Science."
            }
        },
        {
            "source": "machine_learning",
            "target": "artificial_intelligence",
            "type": "subsetOf",
            "metadata": {
                "justification": "Machine Learning is a specialized field belonging within Artificial Intelligence."
            }
        },
        {
            "source": "deep_learning",
            "target": "machine_learning",
            "type": "subsetOf",
            "metadata": {
                "justification": "Deep Learning is a specialized approach belonging within Machine Learning."
            }
        },
        {
            "source": "convolutional_neural_network",
            "target": "deep_learning",
            "type": "subsetOf",
            "metadata": {
                "justification": "A Convolutional Neural Network is a specific neural network architecture belonging within the broader conceptual domain of Deep Learning."
            }
        },
        {
            "source": "backpropagation",
            "target": "deep_learning",
            "type": "subsetOf",
            "metadata": {
                "justification": "Backpropagation is a neural-network training algorithm belonging within the methodological domain of Deep Learning."
            }
        },
        {
            "source": "gradient_descent",
            "target": "machine_learning",
            "type": "subsetOf",
            "metadata": {
                "justification": "Gradient Descent is an optimization algorithm belonging within the methodological domain of Machine Learning."
            }
        },
        {
            "source": "computer_vision",
            "target": "computer_science",
            "type": "subsetOf",
            "metadata": {
                "justification": "Computer Vision is a specialized field belonging within Computer Science."
            }
        },
        {
            "source": "natural_language_processing",
            "target": "computer_science",
            "type": "subsetOf",
            "metadata": {
                "justification": "Natural Language Processing is a specialized field belonging within Computer Science."
            }
        },
        {
            "source": "linear_algebra",
            "target": "machine_learning",
            "type": "prerequisiteOf",
            "metadata": {
                "justification": "Understanding linear algebra provides prerequisite knowledge for understanding vectors, matrices, and transformations used in Machine Learning."
            }
        },
        {
            "source": "calculus",
            "target": "gradient_descent",
            "type": "prerequisiteOf",
            "metadata": {
                "justification": "Understanding calculus, particularly derivatives and gradients, provides prerequisite knowledge for understanding Gradient Descent."
            }
        },
        {
            "source": "machine_learning",
            "target": "deep_learning",
            "type": "prerequisiteOf",
            "metadata": {
                "justification": "Understanding fundamental Machine Learning concepts provides prerequisite knowledge for understanding Deep Learning."
            }
        },
        {
            "source": "linear_algebra",
            "target": "deep_learning",
            "type": "prerequisiteOf",
            "metadata": {
                "justification": "Understanding linear algebra provides prerequisite knowledge for understanding vector and matrix operations used in Deep Learning."
            }
        },
        {
            "source": "backpropagation",
            "target": "convolutional_neural_network",
            "type": "prerequisiteOf",
            "metadata": {
                "justification": "Understanding Backpropagation provides prerequisite knowledge for understanding how the parameters of Convolutional Neural Networks are trained."
            }
        }
    ],
    "metadata": {
        "source_context": "Artificial Intelligence and machine learning curriculum",
        "domain": "Computer Science",
        "extraction_date": "2026-08-16"
    }
}
```

---

## Example 2: Physics

```json
{
    "entities": [
        {
            "id": "physics",
            "text": "Physics",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Natural science concerned with matter, energy, motion, and their interactions"
            }
        },
        {
            "id": "quantum_mechanics",
            "text": "Quantum Mechanics",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Physical theory describing matter and energy at microscopic scales"
            }
        },
        {
            "id": "wave_particle_duality",
            "text": "Wave-Particle Duality",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Quantum phenomenon describing the wave-like and particle-like behavior of quantum objects"
            }
        },
        {
            "id": "schrodinger_equation",
            "text": "Schrödinger Equation",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Equation describing the evolution of quantum states"
            }
        },
        {
            "id": "quantum_tunneling",
            "text": "Quantum Tunneling",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Quantum phenomenon in which a particle has a nonzero probability of passing through a classically forbidden barrier"
            }
        },
        {
            "id": "linear_algebra",
            "text": "Linear Algebra",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Mathematical field concerning vector spaces, matrices, and linear transformations"
            }
        },
        {
            "id": "calculus",
            "text": "Calculus",
            "type": "ScientificConcept",
            "metadata": {
                "description": "Mathematical field concerning limits, derivatives, integrals, and continuous change"
            }
        }
    ],
    "relationships": [
        {
            "source": "quantum_mechanics",
            "target": "physics",
            "type": "subsetOf",
            "metadata": {
                "justification": "Quantum Mechanics is a specialized theory within the broader field of Physics."
            }
        },
        {
            "source": "wave_particle_duality",
            "target": "quantum_mechanics",
            "type": "subsetOf",
            "metadata": {
                "justification": "Wave-Particle Duality is a specific quantum phenomenon belonging to the broader conceptual domain of Quantum Mechanics."
            }
        },
        {
            "source": "schrodinger_equation",
            "target": "quantum_mechanics",
            "type": "subsetOf",
            "metadata": {
                "justification": "The Schrödinger Equation is a mathematical formalism belonging to Quantum Mechanics."
            }
        },
        {
            "source": "quantum_tunneling",
            "target": "quantum_mechanics",
            "type": "subsetOf",
            "metadata": {
                "justification": "Quantum Tunneling is a specific quantum phenomenon belonging to Quantum Mechanics."
            }
        },
        {
            "source": "calculus",
            "target": "schrodinger_equation",
            "type": "prerequisiteOf",
            "metadata": {
                "justification": "Understanding calculus, particularly differential equations, provides prerequisite knowledge for understanding the Schrödinger Equation."
            }
        },
        {
            "source": "linear_algebra",
            "target": "quantum_mechanics",
            "type": "prerequisiteOf",
            "metadata": {
                "justification": "Understanding linear algebra provides prerequisite knowledge for working with quantum states, vectors, operators, and matrices in Quantum Mechanics."
            }
        }
    ],
    "metadata": {
        "source_context": "Quantum physics educational curriculum",
        "domain": "Physics",
        "extraction_date": "2026-08-16"
    }
}
```
""".strip()




GRAPH_EXTRACTION_PROMPT = fr"""
{_base_prompt_curriculium}
# the ontology that you must follow its rules:
{_ontology_prompt}
# The JSON format output that you must STRICTLY follow its rules:
your output should follow these rules:
{_JSON_prompt}
""".strip()