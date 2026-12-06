import java.io.File;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.*;

import org.coode.owlapi.manchesterowlsyntax.ManchesterOWLSyntaxEditorParser;
import org.semanticweb.HermiT.Reasoner;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.io.RDFXMLOntologyFormat;
import org.semanticweb.owlapi.expression.ShortFormEntityChecker;
import org.semanticweb.owlapi.model.*;
import org.semanticweb.owlapi.profiles.OWL2DLProfile;
import org.semanticweb.owlapi.profiles.OWLProfileReport;
import org.semanticweb.owlapi.profiles.OWLProfileViolation;
import org.semanticweb.owlapi.reasoner.InferenceType;
import org.semanticweb.owlapi.util.BidirectionalShortFormProviderAdapter;
import org.semanticweb.owlapi.util.DLExpressivityChecker;
import org.semanticweb.owlapi.util.SimpleIRIMapper;
import org.semanticweb.owlapi.util.SimpleShortFormProvider;

/**
 * Runs HermiT on the admission ontology. - AI HELPED GENERATE THIS CODE!
 *
 * Usage: java -cp HermiT.jar:owl/build Reason tbox.ofn abox.ofn queries.tsv out.json [merged.owl]
 * (the .ofn files must not contain # comments: OWL API 3 cannot parse them; owl/reason.py strips them)
 *
 * Writes: consistency, OWL 2 DL profile check, expressivity, entity counts,
 * all inferred named types and selected object property values per individual,
 * and the instances of every DL query (Manchester syntax) in queries.tsv.
 */
public class Reason {
    static final String NS = "http://example.org/kr-admission#";
    static final String[] PROPS = {"hasRoute", "hasOutcome", "hasApplicableRequirement", "passedCourse",
        "coversSubjectArea", "countsToward", "satisfiesRequirement", "hasStatus", "hasCondition",
        "addressesRequirement", "includesCourse"};

    public static void main(String[] args) throws Exception {
        File tbox = new File(args[0]);
        File abox = new File(args[1]);
        File queries = new File(args[2]);
        File out = new File(args[3]);

        OWLOntologyManager m = OWLManager.createOWLOntologyManager();
        m.addIRIMapper(new SimpleIRIMapper(IRI.create("http://example.org/kr-admission/tbox"), IRI.create(tbox)));
        OWLOntology aboxOnt = m.loadOntologyFromOntologyDocument(abox);
        OWLDataFactory df = m.getOWLDataFactory();

        // one merged ontology so that profile check and reasoner see everything
        OWLOntology ont = m.createOntology(IRI.create("http://example.org/kr-admission/all"));
        for (OWLOntology o : aboxOnt.getImportsClosure()) m.addAxioms(ont, o.getAxioms());

        if (args.length > 4) m.saveOntology(ont, new RDFXMLOntologyFormat(), IRI.create(new File(args[4])));

        StringBuilder js = new StringBuilder("{\n");
        OWLProfileReport rep = new OWL2DLProfile().checkOntology(ont);
        js.append("  \"owl2_dl\": ").append(rep.isInProfile()).append(",\n");
        js.append("  \"profile_violations\": [");
        int k = 0;
        for (OWLProfileViolation v : rep.getViolations()) {
            if (k++ > 0) js.append(", ");
            js.append(q(v.toString()));
        }
        js.append("],\n");
        js.append("  \"expressivity\": ").append(q(new DLExpressivityChecker(Collections.singleton(ont)).getDescriptionLogicName())).append(",\n");

        OWLOntology tb = null;
        for (OWLOntology o : aboxOnt.getImportsClosure()) if (o != aboxOnt) tb = o;
        js.append("  \"tbox_counts\": ").append(counts(tb)).append(",\n");
        js.append("  \"all_counts\": ").append(counts(ont)).append(",\n");

        long t0 = System.currentTimeMillis();
        Reasoner r = new Reasoner(ont);
        boolean consistent = r.isConsistent();
        js.append("  \"consistent\": ").append(consistent).append(",\n");
        if (!consistent) {
            js.append("  \"reasoning_ms\": ").append(System.currentTimeMillis() - t0).append("\n}\n");
            write(out, js);
            System.out.println("INCONSISTENT");
            return;
        }
        r.precomputeInferences(InferenceType.CLASS_HIERARCHY, InferenceType.CLASS_ASSERTIONS,
            InferenceType.OBJECT_PROPERTY_ASSERTIONS);
        js.append("  \"reasoning_ms\": ").append(System.currentTimeMillis() - t0).append(",\n");

        // inferred types and property values per individual
        js.append("  \"individuals\": {\n");
        List<OWLNamedIndividual> inds = new ArrayList<OWLNamedIndividual>(ont.getIndividualsInSignature());
        Collections.sort(inds);
        for (int i = 0; i < inds.size(); i++) {
            OWLNamedIndividual ind = inds.get(i);
            js.append("    ").append(q(sf(ind))).append(": {\"types\": [");
            List<String> ts = new ArrayList<String>();
            for (OWLClass c : r.getTypes(ind, false).getFlattened()) if (!c.isOWLThing()) ts.add(sf(c));
            Collections.sort(ts);
            js.append(join(ts)).append("]");
            for (String p : PROPS) {
                OWLObjectProperty op = df.getOWLObjectProperty(IRI.create(NS + p));
                List<String> vs = new ArrayList<String>();
                for (OWLNamedIndividual v : r.getObjectPropertyValues(ind, op).getFlattened()) vs.add(sf(v));
                if (vs.isEmpty()) continue;
                Collections.sort(vs);
                js.append(", ").append(q(p)).append(": [").append(join(vs)).append("]");
            }
            js.append("}").append(i < inds.size() - 1 ? ",\n" : "\n");
        }
        js.append("  },\n");

        // DL queries
        Set<OWLOntology> onts = Collections.singleton(ont);
        ShortFormEntityChecker checker = new ShortFormEntityChecker(
            new BidirectionalShortFormProviderAdapter(m, onts, new SimpleShortFormProvider()));
        js.append("  \"queries\": {\n");
        List<String> lines = Files.readAllLines(queries.toPath(), StandardCharsets.UTF_8);
        boolean first = true;
        for (String line : lines) {
            if (line.trim().isEmpty() || line.startsWith("#")) continue;
            String[] parts = line.split("\t", 2);
            ManchesterOWLSyntaxEditorParser p = new ManchesterOWLSyntaxEditorParser(df, parts[1]);
            p.setDefaultOntology(ont);
            p.setOWLEntityChecker(checker);
            OWLClassExpression ce = p.parseClassExpression();
            List<String> res = new ArrayList<String>();
            for (OWLNamedIndividual v : r.getInstances(ce, false).getFlattened()) res.add(sf(v));
            Collections.sort(res);
            if (!first) js.append(",\n");
            first = false;
            js.append("    ").append(q(parts[0])).append(": {\"query\": ").append(q(parts[1]))
              .append(", \"instances\": [").append(join(res)).append("]}");
        }
        js.append("\n  }\n}\n");
        write(out, js);
        r.dispose();
        System.out.println("CONSISTENT");
    }

    static String counts(OWLOntology o) {
        int named = 0;
        for (OWLClass c : o.getClassesInSignature()) if (!c.isOWLThing() && !c.isOWLNothing()) named++;
        return "{\"classes\": " + named
            + ", \"object_properties\": " + o.getObjectPropertiesInSignature().size()
            + ", \"data_properties\": " + o.getDataPropertiesInSignature().size()
            + ", \"individuals\": " + o.getIndividualsInSignature().size()
            + ", \"logical_axioms\": " + o.getLogicalAxiomCount()
            + ", \"property_chains\": " + o.getAxiomCount(AxiomType.SUB_PROPERTY_CHAIN_OF) + "}";
    }

    static String sf(OWLEntity e) {
        String s = e.getIRI().toString();
        return s.startsWith(NS) ? s.substring(NS.length()) : s;
    }

    static String join(List<String> xs) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < xs.size(); i++) { if (i > 0) b.append(", "); b.append(q(xs.get(i))); }
        return b.toString();
    }

    static String q(String s) {
        return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", " ") + "\"";
    }

    static void write(File f, StringBuilder b) throws Exception {
        PrintWriter w = new PrintWriter(f, "UTF-8");
        w.print(b);
        w.close();
    }
}
