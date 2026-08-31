# Simulated conversations

## Basic fact writer
Basic fact writer focusing on broadly covering the basic facts about the topic.

### Turn 1
**Writer:** What pollutants are actually in cooking fumes, and how do they differ from ordinary urban PM2.5?

**Queries:** cooking oil fumes composition PM VOC PAH; NSW EPA food outlets emissions odour particulate VOC; indoor cooking PM VOC frying vs boiling

**Expert:** Cooking emissions are a mixed aerosol, not a single gas. New South Wales guidance ranks food-outlet air emissions as odours, greasy fume and fallout, fine particulate matter (solid and aerosol), volatile organic compounds, and air toxics including PAHs, benzene and toluene [5]. Reviews of cooking oil fumes (COFs) describe gas–liquid–solid coexistence, with PM, ultrafine particles, VOCs, PAHs, carbonyls, black carbon and NOx depending on fuel, oil, temperature and method [6][7]. High-temperature frying and grilling generally emit more PM and organics than water-based cooking [7][8]. Indoor frying can produce PM peaks above 300 µg/m³ in ordinary kitchens [9]. These species are chemically and optically different from road-dust or urban background aerosol, which matters when an optical sensor is factory-calibrated on a different test dust [13][16].

### Turn 2
**Writer:** What health-based numbers exist, and are they the same thing as a cooking-fume complaint threshold?

**Queries:** WHO 2021 air quality guidelines PM2.5 24-hour; WHO household fuel combustion emission rate targets; WHO guidelines not legally binding

**Expert:** WHO 2021 air quality guidelines recommend annual PM2.5 of 5 µg/m³ and 24-hour PM2.5 of 15 µg/m³ as health-based targets, plus other gases [10]. WHO also set household-stove emission-rate targets (for example 0.23 mg/min PM2.5 unvented, 0.80 mg/min vented) so that most homes can meet indoor guidelines [11]. WHO states the guidelines are not legally binding standards; governments must consider local conditions before adopting them as law [10]. They are therefore useful as a health context for a complaint, not as an automatic decision that a restaurant has committed an offence.

## Environmental enforcement officer
focuses on how cooking-fume complaints are legally decided

### Turn 1
**Writer:** In Hong Kong, how does EPD actually decide that cooking-fume air pollution exists after a complaint?

**Queries:** Hong Kong LCQ cooking fumes odour EPD investigation Air Pollution Control Ordinance; APCO section 10 abatement notice objectionable odour; EPD pamphlet visible fume objectionable odour

**Expert:** Under the Air Pollution Control Ordinance, an authorized officer who is satisfied that a polluting process is causing or contributing to air pollution that exists or is imminent may issue an air pollution abatement notice [1]. Factors include relative location of source and receptor, locality, time, duration and frequency, and effects such as deposit of particles, objectionable odour, staining, sensory irritation, or other effects the officer considers unreasonable [1]. EPD’s restaurant pamphlet states emissions should not cause an air pollution problem, including odour nuisance, and should be free from visible fume [2]. In a June 2026 Legislative Council reply, EPD said complaint investigations include entering the kitchen to inspect control equipment and carrying out odour assessments at affected locations. The method is an on-site environmental assessment similar to other cities: location, timing, duration, frequency, whether the odour is offensive, presence of visible cooking fumes, and sensory discomfort. EPD declined to set maximum chemical-component concentrations for “objectionable odours,” and said it would continue to watch new technologies [3]. Prosecutions in 2023–2025 for failing to comply with statutory notices were 22, 13 and 12 cases, with average fines about $15,000 [3].

### Turn 2
**Writer:** Do other jurisdictions let a sensor reading by itself prove a restaurant cooking-fume offence?

**Queries:** US restaurant cooker air pollution regulation exemption citizen science AirBeam; China cooking fume online monitor emission limit GB 18483 DB11 1488; NSW EPA food outlet odour complaint investigation

**Expert:** In a Cincinnati citizen-science case, a low-cost AirBeam showed mean PM2.5 of 36.9 µg/m³ within 50 m of a restaurant during cooking versus 13.0 µg/m³ farther away. Sharing the data with officials produced no enforcement because restaurant cookers were outside Ohio EPA jurisdiction, and the sensor was not a Federal Reference or Equivalent Method. A US scan found only seven states regulating food cookers and six specifically exempting them [4]. By contrast, mainland China uses numeric stack limits (national GB 18483 cooking-fume standard, plus tighter local rules such as Beijing DB11/1488-2018: oil fume 1.0 mg/m³, particulate 5 mg/m³, non-methane hydrocarbons 10 mg/m³) and deploys continuous online monitors with light-scattering oil-fume sensors plus equipment-status sensors [17][18][19]. NSW council guidance treats odour complaints as an investigation using checklists, dispersion/stack design and maintenance, not a single ambient PM number [5]. So a sensor can prove an exceedance only where the law already defines a pollutant, a method, a sampling point and a numeric limit.

## Aerosol and sensor scientist
focuses on measurement validity

### Turn 1
**Writer:** Which sensor types actually correspond to “cooking fume,” “PM2.5,” and “odour”?

**Queries:** particulate matter sampler optical particle counter gravimetric BAM TEOM; HJ 1077 infrared oil fume; photoionization detector humidity; colorimetric VOC cooking oil

**Expert:** Regulatory PM mass uses gravimetric filters as the accuracy benchmark, with BAM and TEOM as continuous equivalents; optical particle counters and low-cost PM sensors estimate mass from light scatter using assumed density and size distribution [13]. China’s official cooking-fume mass is a different quantity: oil collected on a filter and measured by infrared spectrophotometry (GB 18483 Appendix A / HJ 1077-2019), not PM2.5 AQI [18][20]. VOC screening uses PIDs, MOS sensors or colorimetric arrays; PIDs are quenched by humidity and are not compound-specific [14][15]. Odour concentration for regulation is typically dynamic olfactometry (dimensionless odour units, as in several Chinese provincial cooking-fume standards with limits such as ≤60 or ≤70) [19]. A cheap indoor PM2.5 gadget therefore does not measure the same thing as an oil-fume IR sample or an odour panel.

### Turn 2
**Writer:** What artefacts make a cooking-fume sensor reading unreliable for a legal decision?

**Queries:** low-cost PM2.5 sensor cooking humidity RH 70%; nephelometer cookstove hygroscopic growth; grease coating ESP plates optical sensor fouling

**Expert:** Optical PM sensors over-read when relative humidity is high (often above about 60–70%) because of hygroscopic growth; cooking-specific chamber tests found performance depleted above RH >70% across several commercial sensors [16][21]. Nephelometers are factory-calibrated on Arizona road dust; cookstove/cooking aerosol has different size and composition, so a gravimetric conversion is required [21]. Sticky oil coats ESP plates and will likewise foul optical cells and PID lamps; EPD notes oily fume rapidly renders ESPs inoperative without cleaning [2]. Low-cost sensors are also not FRM/FEM class, which Ohio regulators cited as a reason not to rely on them [4]. Without co-located reference comparison, humidity correction, and a sampling design that separates cooking hours, wind, and other sources, a spike cannot reliably “decide” that restaurant cooking fume caused air pollution.

## Restaurant operator / control-equipment practitioner
focuses on exhaust systems and operational sensors

### Turn 1
**Writer:** What equipment is supposed to stop cooking-fume complaints, and why do systems still fail during peak service?

**Queries:** EPD electrostatic precipitator hydrovent activated carbon restaurant; cooking fume control equipment peak load interlock; UV-C lamp exhaust hood maintenance

**Expert:** EPD guidance requires high-efficiency control on frying, charbroiling and roasting exhausts, plus odour control if the outlet is near sensitive receptors. Typical train: grease filter → hydrovent/air washer → electrostatic precipitator, with activated carbon or UV-C/ozone only after oil and moisture are removed. Design must be for peak load. EPD recommends interlocking so the kitchen fan stops if control equipment is not working, inspection windows, maintenance logs, ESP plate cleaning weekly to monthly, visual/odour checks at least twice a day at busy hours, and duct cleaning at least every six months [2][12]. Failures in complaints are often equipment left off, plates coated with oil, saturated carbon, or an exhaust discharging into a narrow alley rather than a well-dispersed rooftop stack [2][12][3].

### Turn 2
**Writer:** How can sensors be used on the restaurant side without pretending they replace an officer’s nuisance decision?

**Queries:** China cooking fume online monitor process monitoring ESP current voltage fan status; T/AHEMA 20 probe after precipitator 1 to 1.5 m; EPD inspect control equipment during complaint

**Expert:** Chinese online systems combine a light-scattering oil-fume concentration sensor with process sensors (fan on/off, ESP current/voltage/power) and data logging for a year, with the probe typically 1–1.5 m downstream of the purifier [17][18]. That answers “was the cleaner running and did stack oil-fume stay under the local mg/m³ limit?” It does not by itself answer “was the odour at a bedroom window objectionable?” which remains a receptor and time-of-day question [1][3][5]. A practical complaint package is therefore: (1) status sensors proving the ESP/fan state during the alleged hours, (2) stack or near-source pollutant sensors if a numeric method exists, (3) receptor PM/VOC time series showing cooking-hour correlation and spatial gradient, and (4) officer sensory assessment plus kitchen inspection, which Hong Kong still treats as the decision step [3].
