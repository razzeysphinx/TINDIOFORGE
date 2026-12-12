"""Original industry starter recipes; apply design and sections, never fabricated business details."""
from forge_industries import profile
from forge_templates import template
from forge_components import COMPONENTS

RECIPES={
 "restaurant":("Coffee shop and restaurant","showcase","editorial","spacious","soft",["catalog","information","request","about","faq"],["opening-hours","price-list","feature-grid"],["Actual menu items","Opening hours","Booking capacity if applicable"]),
 "clinic":("Clinic and wellness","minimal","system","spacious","soft",["information","catalog","request","about","faq"],["team-directory","process-steps","opening-hours"],["Actual services","Practitioner eligibility","Appointment durations and availability"]),
 "retail":("Retail storefront","grid","system","balanced","rounded",["catalog","request","information","faq","about"],["specification-table","policy-summary","benefit-checklist"],["Catalog items","Variant prices and stock","Actual fulfillment and return terms"]),
 "salon":("Salon and barber","showcase","editorial","spacious","rounded",["catalog","request","information","about","faq"],["team-directory","price-list","opening-hours"],["Real treatments","Service durations","Provider availability"]),
 "fitness":("Fitness studio","split","system","balanced","soft",["catalog","information","request","about","faq"],["class-schedule","team-directory","equipment-directory"],["Actual classes","Timetables and coaches","Capacity"]),
 "hotel":("Accommodation","portfolio","editorial","spacious","soft",["catalog","information","request","about","faq"],["feature-grid","policy-summary","contact-details"],["Actual rooms","Availability and capacity","Stay policies"]),
 "rental":("Equipment rental","directory","system","balanced","square",["catalog","request","information","faq","about"],["equipment-directory","price-list","policy-summary"],["Equipment list","Rental periods","Actual rental terms"]),
 "professional":("Professional services","minimal","editorial","spacious","square",["information","catalog","request","about","faq"],["process-steps","team-directory","contact-details"],["Actual services","Credentials","Contact information"]),
 "education":("Training and education","sidebar","system","balanced","soft",["catalog","information","request","about","faq"],["class-schedule","milestone-timeline","team-directory"],["Actual courses","Enrollment dates","Fees and requirements"]),
 "agency":("Creative agency","portfolio","editorial","spacious","square",["about","catalog","information","request","faq"],["portfolio-grid","process-steps","team-directory"],["Authorized portfolio","Actual services","Inquiry requirements"]),
 "property":("Property listings","directory","system","balanced","soft",["catalog","request","information","about","faq"],["specification-table","contact-details","policy-summary"],["Actual listings","Viewing availability","Accurate terms"]),
 "nonprofit":("Nonprofit and community","landing","system","spacious","rounded",["about","information","catalog","request","faq"],["milestone-timeline","donation-information","notice-list"],["Actual mission","Current programs","Authorized donation information"]),
 "logistics":("Logistics and transportation","directory","system","balanced","soft",["catalog","information","request","about","faq"],["service-coverage","delivery-stages","contact-escalation"],["Actual coverage areas","Service restrictions and handling requirements","Authorized inquiry contact"]),
 "manufacturing":("Manufacturing and industrial","split","system","balanced","square",["catalog","information","request","about","faq"],["equipment-specifications","quality-criteria","credential-list"],["Verified production capabilities","Actual quality and safety criteria","Quote requirements"]),
 "saas":("Software and SaaS","landing","system","spacious","rounded",["catalog","information","request","faq","about"],["feature-matrix","customer-onboarding","support-questions"],["Actual features and supported environments","Real support and onboarding procedures","Actual plan terms"]),
 "public-services":("Public information and services","minimal","system","spacious","square",["information","catalog","request","faq","about"],["document-index","accessibility-information","community-notices"],["Authorized service information","Current requirements and access arrangements","Official contact details"]),
}
# Page suggestions are editorial structure, not generated business claims.
PAGE_GUIDES={
 "restaurant":[("menu-guide","Menu guide","Describe actual menus, ingredients and ordering arrangements."),("visit-guide","Visit guide","Provide real hours, location and reservation conditions.")],
 "clinic":[("care-services","Care services","Describe actual services, practitioner qualifications and scope."),("appointment-guide","Appointment guide","Describe actual booking, accessibility and preparation requirements.")],
 "retail":[("product-guide","Product guide","Describe real product categories and specifications."),("fulfillment-guide","Fulfillment guide","Describe actual pickup, delivery and return terms.")],
 "salon":[("treatment-guide","Treatment guide","Describe available treatments and actual service durations."),("visit-guide","Visit guide","Describe actual appointment policies and preparation.")],
 "fitness":[("class-guide","Class guide","Describe real classes, timetables and eligibility."),("membership-guide","Membership guide","Describe actual membership terms and facilities.")],
 "hotel":[("stay-guide","Stay guide","Describe actual rooms, amenities and check-in arrangements."),("guest-guide","Guest guide","Describe real access, house rules and booking terms.")],
 "rental":[("equipment-guide","Equipment guide","Describe actual equipment and safe use requirements."),("rental-guide","Rental guide","Describe actual rental periods, fees and return terms.")],
 "professional":[("service-guide","Service guide","Describe actual professional services and qualifications."),("engagement-guide","Engagement guide","Describe the real inquiry and engagement process.")],
 "education":[("course-guide","Course guide","Describe real course content and learning outcomes."),("enrollment-guide","Enrollment guide","Describe actual enrollment dates, requirements and fees.")],
 "agency":[("work-guide","Work guide","Describe authorized projects and verified outcomes."),("project-guide","Project guide","Describe actual services, scope and engagement steps.")],
 "property":[("listing-guide","Listing guide","Describe real listings, features and viewing options."),("viewing-guide","Viewing guide","Describe actual viewing requirements and inquiry terms.")],
 "nonprofit":[("program-guide","Program guide","Describe current programs and eligibility."),("participation-guide","Participation guide","Describe actual participation and authorized donation arrangements.")],
 "logistics":[("coverage-guide","Coverage guide","Describe actual service areas and operational constraints."),("handling-guide","Handling guide","Describe verified handling and handover requirements.")],
 "manufacturing":[("capability-guide","Capability guide","Describe verified equipment, tolerances and production capabilities."),("quality-guide","Quality guide","Describe actual quality controls, evidence and service boundaries.")],
 "saas":[("feature-guide","Feature guide","Describe supported features and actual limitations."),("onboarding-guide","Onboarding guide","Describe real onboarding and support processes.")],
 "public-services":[("service-guide","Service guide","Describe authorized and current public service information."),("access-guide","Access guide","Describe verified accessibility and service access arrangements.")],
}
# Additional editorial guides require actual authored facts, never generated claims.
ADDITIONAL_GUIDES={
 "restaurant":("dietary-guide","Dietary and allergen information","Provide verified ingredients, allergen disclosures and actual cross-contact procedures."),
 "clinic":("access-guide","Access and patient information","Describe verified access arrangements, service boundaries and actual contact procedures."),
 "retail":("care-guide","Product care and support","Describe actual care instructions, support and warranty conditions."),
 "salon":("aftercare-guide","Treatment aftercare","Provide actual business-approved preparation and aftercare guidance."),
 "fitness":("facility-guide","Facilities and access","Describe actual equipment, accessibility and participation conditions."),
 "hotel":("arrival-guide","Arrival and access","Describe real arrival times, access arrangements and transport information."),
 "rental":("handover-guide","Equipment handover","Describe actual inspection, handover and return procedures."),
 "professional":("scope-guide","Scope and fees","Explain agreed service scope, actual fee arrangements and exclusions."),
 "education":("support-guide","Learner support","Describe actual learner support, accessibility and assessment arrangements."),
 "agency":("delivery-guide","Project delivery","Describe agreed deliverables, review stages and handover arrangements."),
 "property":("disclosure-guide","Property disclosures","Provide verified property details, constraints and required disclosures."),
 "nonprofit":("impact-guide","Program impact","Describe verified outcomes, actual evidence and limitations without invented metrics."),
 "logistics":("quote-guide","Quote requirements","Provide actual shipment or service details needed for a quote; no shipment tracking or live rates."),
 "manufacturing":("specification-guide","Specification and quote requirements","Describe actual specification, quantity and quote requirements."),
 "saas":("support-guide","Support and privacy","Describe actual support terms and approved privacy information; do not invent compliance claims."),
 "public-services":("contact-guide","Official contacts","Provide verified official contact routes and requirements; no emergency dispatch or official transaction processing."),
}
ADDITIONAL_COMPONENTS={
 "restaurant":("ingredient-guide","visit-overview"),
 "clinic":("appointment-options","access-arrangements"),
 "retail":("product-variants","order-journey"),
 "salon":("service-disclosures","session-preparation"),
 "fitness":("facility-facts","participation-guide"),
 "hotel":("room-options","visitor-guidelines"),
 "rental":("equipment-handover","operating-constraints"),
 "professional":("engagement-models","fee-disclosures"),
 "education":("course-formats","enrollment-path"),
 "agency":("project-retrospective","implementation-path"),
 "property":("service-disclosures","access-requirements"),
 "nonprofit":("community-impact","funding-disclosure"),
 "logistics":("operating-constraints","handover-guide"),
 "manufacturing":("inspection-points","operating-constraints"),
 "saas":("release-history","service-disclosures"),
 "public-services":("application-requirements","contact-details"),
}
def get(industry):
    if not isinstance(industry,str) or industry not in RECIPES:
        raise ValueError("Unknown starter recipe")
    name,layout,font,density,radius,sections,components,required=RECIPES[industry]
    template(layout)
    return {"id":industry,"name":name,"industry":industry,"layout":layout,"accent":profile(industry)["accent"],"design":{"font":font,"density":density,"radius":radius,"motion":"none"},"sections":list(sections),"suggested_components":[{"id":c,"name":COMPONENTS[c][0]} for c in [*components,*ADDITIONAL_COMPONENTS[industry]]],"required_business_information":list(required),"suggested_pages":[dict(slug=slug,title=title,content_prompt=prompt) for slug,title,prompt in [*PAGE_GUIDES[industry],ADDITIONAL_GUIDES[industry]]],"business_module":profile(industry)["module"],"provenance":"Original Forge starter configuration; no third-party template or business content"}
def catalog():
    return [get(key) for key in RECIPES]
