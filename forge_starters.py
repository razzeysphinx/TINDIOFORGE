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
}
def get(industry):
    if not isinstance(industry,str) or industry not in RECIPES:
        raise ValueError("Unknown starter recipe")
    name,layout,font,density,radius,sections,components,required=RECIPES[industry]
    template(layout)
    return {"id":industry,"name":name,"industry":industry,"layout":layout,"accent":profile(industry)["accent"],"design":{"font":font,"density":density,"radius":radius,"motion":"none"},"sections":list(sections),"suggested_components":[{"id":c,"name":COMPONENTS[c][0]} for c in components],"required_business_information":list(required),"suggested_pages":[dict(slug=slug,title=title,content_prompt=prompt) for slug,title,prompt in PAGE_GUIDES[industry]],"business_module":profile(industry)["module"],"provenance":"Original Forge starter configuration; no third-party template or business content"}
def catalog():
    return [get(key) for key in RECIPES]
