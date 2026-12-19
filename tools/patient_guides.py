"""Editorial content for /blog/. Keep published paths and original publication dates stable."""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Guide:
    path: str
    title: str
    topic: str
    intro: str
    body: str
    photo: str
    alt: str
    related: tuple[str, ...]
    published: date | None = None
    updated: date | None = None


ESTIMATE = "/blog/alberta-dental-cleaning-estimate/"
RECORDS = "/blog/transferring-dental-records-edmonton/"
FIRST_VISIT = "/blog/child-first-dental-visit/"
STUDENT = "/blog/university-of-alberta-student-dental-plan/"


NEW_GUIDES = (
    Guide(
        ESTIMATE, "How to read a dental cleaning estimate in Alberta", "Dental fees",
        "Start with the number of scaling units. Then check whether the estimate also includes an exam, polishing or X-rays. Two quotes for a cleaning can cover quite different visits.",
        """
        <h2>What does a unit of scaling mean?</h2>
        <p>Scaling is the part of a cleaning when a hygienist or dentist removes buildup from your teeth, including along the gumline. In the <a href="https://www.albertadentalassociation.ca/wp-content/uploads/2026/01/2026_AbbreviatedDentalFeeGuideForGeneralDentists.pdf#page=5">Alberta Dental Association’s 2026 fee guide</a>, one unit represents 15 minutes of scaling.</p>
        <table>
          <caption>Common scaling codes on an Alberta estimate</caption>
          <thead><tr><th scope="col">Code</th><th scope="col">Units</th><th scope="col">Scaling time</th></tr></thead>
          <tbody>
            <tr><th scope="row">11111</th><td>1</td><td>15 minutes</td></tr>
            <tr><th scope="row">11112</th><td>2</td><td>30 minutes</td></tr>
            <tr><th scope="row">11113</th><td>3</td><td>45 minutes</td></tr>
          </tbody>
        </table>
        <p>Here’s an example. You’ve set aside an hour for your appointment, but the estimate says 11112. That accounts for 30 minutes of scaling. The code tells you nothing about how long the dentist’s exam will take or whether it’s included.</p>
        <h2>Which lines should I compare?</h2>
        <ul class="list">
          <li><strong>Exam.</strong> Check whether you’re looking at a complete exam as a new patient or a recall exam as a returning patient.</li>
          <li><strong>Cleaning.</strong> Look for scaling and a separate line for polishing. Ask what happens if you need more or less time than estimated.</li>
          <li><strong>X-rays.</strong> Check which images are included. If another office took some recently, ask about <a href="/blog/transferring-dental-records-edmonton/">transferring your X-rays</a> before your visit.</li>
        </ul>
        <h2>What will I pay at the front desk?</h2>
        <p>The Alberta guide lists suggested fees. Each office sets its own fees. Ask the office for an itemized estimate, then ask your plan how much it expects to pay for each code. If you had a cleaning earlier this year, check how many scaling units you have left.</p>
        <blockquote>“Could you walk me through the total, what my plan is expected to pay and what I should be ready to pay on the day?”</blockquote>
        <p>At 109 Dental in Edmonton, we can often bill a plan directly. Your share depends on your coverage and the care you receive. For questions about your estimate, call our front desk with the estimate in hand.</p>
        """,
        "front-desk.webp", "A visitor speaking with the team at the 109 Dental front desk",
        ("/services/teeth-cleaning/", "/services/dental-checkups/", "/cdcp-insurance/"),
        date(2026, 12, 19),
    ),
    Guide(
        RECORDS, "How do I transfer my dental records and X-rays in Edmonton?", "Changing dentists",
        "Call your new dental office first. Ask which records would help and how to send them securely. Then ask your previous clinic to release copies, including the dates of any X-rays.",
        """
        <h2>Which office should I call first?</h2>
        <p>If you’re coming to 109 Dental, call <a href="tel:+17804355300">(780) 435-5300</a> with the name of your previous office and the approximate date of your last visit. We can help you work out what to request and where it should go.</p>
        <p>For example, you may have had a checkup back home and a single X-ray taken at an emergency appointment in Edmonton. Let us know about both visits so you can ask the right office for each image.</p>
        <h2>What should I say to my previous clinic?</h2>
        <blockquote>“I’m switching to 109 Dental in Edmonton. Can you send copies of my recent X-rays and exam notes directly to the new office? How do I give permission, and when should I check that they arrived?”</blockquote>
        <p>The <a href="https://www.cdsab.ca/wp-content/uploads/2019/01/CDSA-SoP-Patient-Records.pdf#page=4">College of Dental Surgeons of Alberta’s patient records standard</a> explains your right to access your records. Ask your former office how it handles release forms and whether a copying fee applies.</p>
        <ul class="list">
          <li>Confirm the receiving office’s contact details before authorizing a transfer.</li>
          <li>Ask about a secure transfer method. Please keep X-rays, health details and insurance numbers out of our online appointment form.</li>
          <li>Call ahead to check that the files arrived and the images can be opened.</li>
        </ul>
        <h2>Will I need new X-rays anyway?</h2>
        <p>That depends on what the previous images show and what your dentist needs to check today. An image of one tooth may be useful for that tooth but leave another area out of view. Ask the dentist which question a new image would answer.</p>
        <p>If you have a toothache or an injury, <a href="/services/emergency-dentist/">call for help</a> while the records are on their way.</p>
        """,
        "reception.webp", "Reception area at 109 Dental in Queen Alexandra, Edmonton",
        ("/new-patients/", "/services/dental-checkups/"),
        date(2026, 12, 19),
    ),
    Guide(
        FIRST_VISIT, "When should my child first see a dentist?", "Children’s visits",
        "Plan your baby’s first dental visit within six months of the first tooth coming in or by their first birthday, whichever comes first.",
        """
        <h2>What if my baby only has one tooth?</h2>
        <p>One tooth is enough to start planning. The <a href="https://www.cda-adc.ca/for-the-public/understanding-your-oral-health/dental-care-children/first-visit">Canadian Dental Association recommends an early assessment</a> so you have a chance to ask about caring for those first teeth before problems arise.</p>
        <p>Here’s how the timing works for two families.</p>
        <ul class="list">
          <li><strong>A first tooth at four months.</strong> Six months later, your baby is ten months old. Aim for a visit by then.</li>
          <li><strong>A first tooth at nine months.</strong> Your baby’s first birthday comes sooner. Use that birthday as your guide.</li>
        </ul>
        <p>If your child is almost one and there’s still no sign of a tooth, you can book the visit and ask about it then. If your child is older and hasn’t been yet, mention that it’s their first time when you call.</p>
        <h2>What happens at the appointment?</h2>
        <p>At 109 Dental in Edmonton, we start with a conversation and a look at your child’s mouth. Tell us how brushing goes at home. If the tricky part is reaching the back teeth or getting a turn with the toothbrush, bring your child’s brush and ask for a demonstration.</p>
        <h2>Three questions to bring along</h2>
        <ul class="list">
          <li>Can you show me how to hold my child so I can see the teeth while I brush?</li>
          <li>What kind of toothpaste should we use, and how much goes on the brush?</li>
          <li>When should we come back, and what should I watch for in the meantime?</li>
        </ul>
        <p>When you call, tell us your child’s age and the time of day they’re usually most comfortable. If you’re planning your own checkup too, ask whether we can arrange separate appointments on the same day.</p>
        """,
        "waiting-room.webp", "The waiting room for families at 109 Dental",
        ("/services/childrens-dentistry/", "/services/family-dentistry/", "/new-patients/"),
        date(2026, 12, 19),
    ),
    Guide(
        STUDENT, "Can I use my U of A dental plan off campus?", "Student benefits",
        "Yes, if you’re covered by the University of Alberta Students’ Union dental plan, you can use its insured benefits at an off-campus dentist. Extra network savings depend on the provider.",
        """
        <h2>Does the dentist have to be in the network?</h2>
        <p>The <a href="https://uasu.alumo.ca/alumo-networks">UASU plan’s provider guide</a> says you can choose your dentist and still use the insured portion of your plan. A participating office may offer additional savings. Check the current network directory for the dentist you’re seeing before counting on a discount.</p>
        <p>If you’re in a graduate student plan or covered through a family member, check that plan’s rules separately. The steps below are for the Students’ Union plan.</p>
        <h2>What should I check before booking a cleaning?</h2>
        <ol class="list">
          <li><strong>Confirm enrolment.</strong> Look at your student fee account and <a href="https://uasu.alumo.ca/eligibility">check eligibility with Alumo</a>. If you started in winter or opted out previously, confirm the date your coverage starts.</li>
          <li><strong>Find your plan level.</strong> The <a href="https://uasu.alumo.ca/dental">Basic and Comprehensive dental plans</a> have different limits. Check how much of your yearly benefit remains.</li>
          <li><strong>Get the procedure codes.</strong> Ask the office for an <a href="/blog/alberta-dental-cleaning-estimate/">itemized estimate</a>. Check the exam, X-rays and scaling against your plan separately.</li>
        </ol>
        <p>Suppose you had a checkup back home over the summer. Give the plan that date and ask when another exam is eligible. You can also ask your previous dentist to <a href="/blog/transferring-dental-records-edmonton/">send your recent X-rays</a>.</p>
        <h2>Do I pay at the appointment?</h2>
        <p>Call the office to ask whether it can bill your plan directly and how much you may need to pay that day. If you pay in full, keep your itemized receipt and follow the <a href="https://uasu.alumo.ca/claim">UASU claim instructions</a>.</p>
        <p>Coming from campus? 109 Dental is in Suite 204 at 7125 109 Street NW in Edmonton. There are bus stops along 109 Street and free patient parking at the building. You can <a href="/contact/">check the map and office hours</a> before fitting a visit between classes.</p>
        """,
        "exterior.webp", "The building at 7125 109 Street NW in Edmonton",
        ("/cdcp-insurance/", "/new-patients/"),
        date(2026, 12, 19),
    ),
)
