# Workstream E: Novelty, prior art, research-paper angle (SHRAVAN sentinel pod)

Date: 2026-11-18. Budget used: 17 WebSearch, 8 WebFetch (3 fetches wasted on >10 MB arXiv PDFs). Labels: [V] verified from a fetched/search-returned source (URL given), [E] estimate, [J] judgement. Search snippets are secondary summaries; items marked [V-snippet] were seen only in search-result text, not the full paper.

## 1. DARPA SubT breadcrumb / comms-node deployment

| Team | Mechanism | Count | Sensing on node? | Source |
|---|---|---|---|---|
| CERBERUS (winner, 23 pts) | "Carrier" ANYmal carries 4 WiFi breadcrumb modules; lowers torso, electromagnet release, modules slide down a carbon-fibre tube and open upright. Deployment decided by human supervisor, not automated. [V-snippet] | 4 per Carrier (total per run not confirmed) | Relay only, none reported [J] | https://arxiv.org/pdf/2207.04914 |
| CSIRO Data61 (2nd, 23 pts) | Tracked robots drop nodes; node auto-deploys after a delay by extending ground plates and antennae; ANYmal "Carrier" also places "communication-extender modules"; operator triggers drops. [V-snippet] | not found | Relay only [J] | https://algorithm.data61.csiro.au/how-team-csiros-data61-won-silver-at-the-robot-olympics ; https://arxiv.org/pdf/2302.13230 |
| CoSTAR (NeBula) | "ACHORD" = networking co-designed with radio droppables; robots autonomously monitor, map, extend the network and restore connectivity with droppable radios; tested in SubT Finals environment. Droppable hardware on robot back (media-day observer). [V-snippet] | not found | Comms/network-health only [J] | https://arxiv.org/pdf/2504.13461v1.pdf (not read in full; PDF >10 MB) ; https://arxiv.org/pdf/2302.13230 |
| MARBLE | IEEE Spectrum: experimented with puck-shaped deployable mesh nodes; autonomy-first, assumes intermittent comms. Final-event lessons: https://arxiv.org/pdf/2301.00771v2 | not found | not found | https://spectrum.ieee.org/how-teams-are-solving-the-biggest-challenge-at-darpa-subt |
| Explorer (team) | Not found in my searches. NOTE "Explorer" is also the name of a CERBERUS/CSIRO ANYmal role, not only a team. | not found | not found | n/a |
| CTU-CRAS-NORLAB | Relay-dropping details not found. | not found | not found | n/a |

Pattern [J]: SubT nodes were passive-sensing-free RF relays (breadcrumbs), dropped by operator decision, ejected from a tube/rack, a few per robot. Their value was connectivity, not detection. The SubT problem (artifact detection by the robot, comms back to base) never used the dropped node as a persistent detector. Spectrum notes droppable puck nodes that flip upright and erect antennas after the robot drives away, i.e. self-orienting relays are not new.

## 2. Robot-deployed sensor networks, aid delivery, throwables

- Mobile platform dropping self-contained WSN nodes, with accelerometer collapse sensors and an emergency button, early stage: https://www.ibr.cs.tu-bs.de/papers/rottman-extremecom2013-demo.pdf [V-snippet]
- Rescue robot that launches impact-resistant nodes (air-cushion buffer) into underground spaces: Sensor Review paper (https://www.emerald.com/insight/content/doi/10.1108/02602281211257551/full/html) and Robomec 2012 abstract https://www.jstage.jst.go.jp/article/jsmermd/2012/0/2012__2A1-O10_1/_article/-char/en [V-snippet]
- Crawler robot with dropping platform for multi-hop ad hoc comm devices at fire scenes: https://ieeexplore.ieee.org/document/9649987 [V-snippet]
- Mother robot launching disposable "daughter robots" into rubble, ZigBee network in artificial rubble: https://openaccess.wgtn.ac.nz/articles/thesis/Modelling_Wireless_Robots_for_Urban_Search_and_Rescue_in_Artificial_Rubble/16973620 [V-snippet]
- Bounce Imaging Explorer: softball-size throwable with six cameras, gas and temperature sensing, about $1,495 (2015); orientation-independent by symmetry, not described as self-righting: https://petapixel.com/2015/07/02/the-explorer-is-a-tactical-360-ball-camera-that-can-be-thrown-into-danger [V-snippet]
- Squishy Robotics: tensegrity robot dropped from drones, thrown into confined spaces (robot, not a pod): https://seedfund.nsf.gov/news/SquishyRobotics [V-snippet]
- Aid delivery: Sandia Gemini-Scout (mine rescue, carries food, air packs, medicine), Japan QUINCE (water, food, phones), JGSDF quadrupeds at Noto carrying water/medical supplies. https://www.fastcompany.com/1678731/six-rescue-robots-that-could-save-your-life ; https://phys.org/news/2010-07-japanese-rescue-bot-disaster-survivors-video.html ; https://www.ghostrobotics.io/case-studies/autonomous-robots-for-earthquake-disaster-relief [V-snippet]. These carry the supplies to the victim; I found no example in which the aid pack is itself a persistent listening node left behind.

## 3. Acoustic victim localisation

- Delsar LifeDetector (Savox): seismic/acoustic listening, rubble acts as one large microphone, Mini kit = 2 seismic sensors + 1 acoustic probe, 1 Hz to 3 kHz, ~10 h battery, records last 5 minutes. Human-placed, human-operated. https://www.firehouse.com/rescue/technical-rescue/structural-collapse/product/10181928/con-space-communications-delsar-life-detector ; https://www.allsafeindustries.com/Delsar-Mini-2-Sensor-Seismic-Acoustic-Listening-System.aspx [V-snippet]
- Drone-borne 16-mic array for voices from rubble: https://www.titech.ac.jp/english/news/2017/040159 ; MAV TDOA+Doppler: https://infoscience.epfl.ch/record/181795/files/Basiri.2012_IROS_Acoustic_localisation.pdf ; rescue-robot mic array: https://next.sciencegate.app/document/10.1109/ccdc.2011.5968253 [V-snippet]
- Large-aperture (3 to 20 m) low-frequency array patent for buried survivors, with sensor-position calibration (US 11172289): https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11172289 [V-snippet]
- Cyborg cockroach mic backpacks, 3-mic direction estimate: https://www.labmanager.com/cockroach-cyborgs-use-microphones-to-detect-trace-sounds-12730 [V-snippet]
- Not found: a paper using a dropped, networked set of mics with TDOA localisation of tapping, or a robot-dropped acoustic node that actively hails and listens. [E] absence only means my 17 searches did not find it.

## 4. Vital-sign radar on robots

- Robot-mounted SFCW through-wall radar, multi-person detection + breathing estimation, 62 scenarios, public data: https://arxiv.org/pdf/2305.15795 [V-snippet]. This is the key prior art for a robot-borne breathing radar.
- UWB through rubble: TGRS 2014 (https://unpaywall.org/10.1109%2FTGRS.2014.2309141), Delft/GeoZondas (https://repository.tudelft.nl/file/File_d18d2a91-3091-4fd2-9c16-8c56ca431293), thesis on breathing through rubble heap (https://db-thueringen.de/servlets/MCRFileNodeServlet/dbt_derivate_00041155/ilm1-2017000737.pdf), survey https://pmc.ncbi.nlm.nih.gov/articles/PMC6650952, EMI limits https://www.frontiersin.org/journals/earth-science/articles/10.3389/feart.2023.1158764/epub, drone-mounted https://www.aa.washington.edu/sites/aa/files/news/research-showcase/marc-alwan-undergrad-showcase-2024.pdf [V-snippet]
- Low-cost 24 GHz Raspberry Pi SAR node (PULSE, EIT 2026): https://ecasp.ece.iit.edu/publications/2012-present/EIT2026_96.pdf [V-snippet]
- Not found: legged-robot-mounted breathing radar for rescue. [J] A RHex-style gait vibrates the sensor, so a stationary pod is the natural platform for micro-motion radar; but 24/60 GHz mmWave penetrates rubble poorly [E], so a pod radar only works for victims in voids or under light cover.

## 5. Patents

Google Patents search pages are JS-rendered; WebFetch of the search URL returned only the page title, so I relied on web-search hits and fetched individual patent pages. Indian records: https://iprsearch.ipindia.gov.in/PublicSearch/ is reachable (form with title/abstract/IPC fields, CAPTCHA required), so I could not run a query; the team must search it manually (suggested IPC: B25J, G08B 21/02, H04W 84/18, B64D 1/00; keywords: "rescue", "sensor node", "victim").

Real hits (none is a close match):
- US10254114 (WilliamsRDM, filed 2017-06-23): self-righting terrain sensor node, domed top, weighted rounded bottom, solar; aerial drop only, no ground robot, no victims. Fetched: https://patents.google.com/patent/US10254114B2/en [V]
- US10680662B2 (China Univ. of Mining and Technology Beijing, filed 2017-12-27, granted 2020-06-09): two-shell ejection-deployed wireless sensor node for post-disaster sensing; temperature/gas/light/camera, no mic, no robot, no self-righting. Fetched: https://patents.google.com/patent/US10680662B2/en [V]
- US7400357 "Remotely delivered, self-deployed multi-function sensor": self-righting spring and jointed arms, imaging and seismic sensors [V-snippet]: https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7400357
- US11172289: large-aperture low-frequency acoustic array for locating survivors under collapsed buildings [V-snippet].
- US7429936B2 parasitic mobility in sensor networks (mobile hosts carry nodes) [V-snippet]: https://patents.google.com/patent/US7429936
- Not found: any patent combining ground-robot deployment + persistent listening pod + water payload. [E] My coverage was 3 patent-oriented searches, so a freedom-to-operate search by a professional or via InPASS/Espacenet is still needed before any claim of "no patent exists".

## 6. What is new vs already done

Already done (do not claim): relay nodes dropped by ground robots (SubT, many); self-righting/impact-resistant sensor nodes (patents above, Spectrum puck nodes); throwable sensing balls; aid-carrying rescue robots; robot-mounted breathing radar; seismic/acoustic life detectors; TDOA with mic arrays on robots/drones; ESP-NOW/WSN mesh basics.

Plausibly new [J] (needs a deeper search before claiming): (a) the aid pack itself is the sensor housing, so the payload justifies leaving the node next to the victim and the victim's reaction (drinking, tapping) is an interaction channel; (b) active "hail-and-listen" interrogation by an abandoned node, turning a ~2 s robot observation into minutes-hours of monitoring; (c) a quantitative persistence model with field-style test-bed validation (I found no such measurement). The combination, not any single component, is the novelty. Honest framing: "dual-use payload-as-sensor for persistent victim monitoring".

## 7. Ranked innovation angles (cheap, demonstrable)

1. Persistent-sensing detection-probability model with hail-and-listen (best). Hypothesis: P(detect) = 1 - exp(-lambda_eff T), where lambda_eff = lambda * p_d (per-tap detection prob given range/rubble attenuation) and hailing raises lambda by prompting responses. Cost: ESP32-C3 + MEMS mic + speaker, about USD 15 per pod [E]. Risk low. Novelty moderate (the measurement). Real victims are not Poisson (fatigue, unconsciousness) - state as a model limitation.
2. Pods as sensing breadcrumb relays (comms + detection dual use). Pods carried by the robot form a multi-hop ESP-NOW chain; metrics: link PDR vs hops and rubble, with pods also reporting detections. Cheap, but ESP-NOW 2.4 GHz through rubble is weak [E] and SubT already did relays, so novelty only comes from the sensing+relay combination. Medium.
3. Multi-pod TDOA tap localisation. Needs sub-ms sync (ESP-NOW timestamping can reach about 100 us to 1 ms [E]); at 343 m/s 1 ms = 34 cm error in air, and in rubble sound is dispersive/diffracted so TDOA assumptions break [J]. Higher novelty, higher risk; good as a secondary result (bearing/zone-level localisation, e.g. "which quadrant"). mmWave breathing on pods ranks below this: heavy prior art and poor rubble penetration. Learned gait is not a pod-novelty angle (RHex gaits well studied).

## 8. Proposed experiment: "Persistence beats a pass"

- Hypothesis H1: A pod dwelling T_pod = 10 min detects a simulated intermittent victim with probability >= 0.9, versus <= 0.2 for a robot-only 2 s pass (and a 10 s stop-and-listen), matching the model 1 - exp(-lambda_eff T) within 0.1 absolute. H2: hailing (prompt every 30 s) raises detection at fixed T by an absolute 0.15 or more versus listen-only.
- Test bed: 1.2 x 1.2 m box of mixed rubble (bricks, boards, rebar offcuts, tiles) with a void; simulated victim = speaker/solenoid tapper under the rubble driven by a Poisson schedule (lambda = 1/20, 1/60 s^-1; random seed logged), with a ground-truth LED/logger. Three rubble depths (10, 30, 50 cm cover) as attenuation levels. Robot-only baseline: SHRAVAN or hand-carried robot mic walking past in 2 s, same detector code. Variants: pod listen-only, pod hail-and-listen.
- n: 3 lambda x 3 depths x 2 modes x 10 trials = about 180 pod trials of 10 min = 30 h of logging; trials can run in parallel with 3 pods [E]. Robot baseline 3 x 3 x 20 passes. Simplify to 2 lambdas x 2 depths if time is short.
- Metrics: time-to-first-detection (Kaplan-Meier curves), P(detect by T), false alarm rate per hour (with ambient noise playback), mesh report latency and delivery ratio, battery drain (mAh per hour, supports the 500 mAh claim).
- Statistics: Clopper-Pearson 95% CIs on proportions; log-rank test pod vs robot; fit lambda_eff by maximum likelihood on exponential survival and report goodness-of-fit (KS test) versus the predicted value; McNemar/Fisher for hail vs listen-only; report effect sizes (risk difference).
- Expected effect size [E]: at lambda=1/60, robot 2 s gives 1-exp(-0.033)=0.03 times p_d; pod 600 s gives 1-exp(-10) which is about 1 times p_d. So the gain is bounded by p_d (probably 0.5 to 0.95 at shallow depth, falling with cover) - the paper's real content is measuring p_d(depth) and calibrating the model.
- Cost [E]: 4 pods x about USD 15-20 + USB speaker/tapper + wood/bricks about USD 80-120 total; no new robot needed.
- Venues (2027): 
  - IROS 2027 paper deadline listed as 1 Mar 2027 on IEEE RAS calendar (https://www.ieee-ras.org/events/category/important-dates/) [V-snippet]; workshop paper/proposal dates not confirmed. Better target: IROS/ICRA workshops (late-breaking, usually 2-6 pages, deadlines typically 1-2 months before the conference) [E].
  - ICRA 2027: main paper deadline was 16 Sep 2026 (past, extended); workshop and tutorial call closed; workshop paper deadlines not published on the page I fetched. https://2027.ieee-icra.org/announcements/call-for-technical-papers/ [V]. Workshop contributions typically due about Mar-Apr 2027 [E].
  - IEEE SSRR 2027: no 2027 CFP found; SSRR 2026 was 2-4 Nov 2026 with a 19 Jun deadline [V-snippet]; so typical 2027 pattern is a June deadline and autumn event [E]. This is the best topical fit (rescue robotics, accepts student work).
  - IEEE GHTC 2027: placeholder only (dates TBD) [V-snippet]; GHTC 2026 (Boulder, 7-10 Oct 2026) deadline extended to 13 May 2026, 4-8 pages. Expect Q2 deadline for 2027 [E]. Good fit for humanitarian framing.
  - IEEE B-HTC 2027 (Bangalore Section humanitarian tech conf; https://bhtc-2027.ieeebangalore.org/?p=36): page fetch failed on TLS; dates not verified. Not Region 10 as I could not find any R10 HTC 2027 listing.
  - RoboCup Symposium 2027: no deadline found; typical Q1 deadline with July event [E]. Advanced Robotics special issue on disaster response had a 31 May 2026 deadline with IROS 2027 presentation option (passed) [V-snippet]: https://lists.robocup.org/archives/list/robocup-rescue-r@lists.robocup.org/thread/VUO4MYREDDO72BY7H3J63IZH6JGHKFVX/

## Open questions
- Per-run SubT node counts for CSIRO/CoSTAR/MARBLE (need full papers; arXiv PDFs exceeded the 10 MB fetch limit).
- Whether any prior work places an active-interrogation acoustic node near victims (extend search: "sentinel", "beacon", "acoustic beacon victim", Japanese/Chinese literature).
- Professional patent FTO: Espacenet/InPASS manual search needed.
- Acoustic propagation: need a pilot to measure tap SNR through the team's actual rubble before fixing depths.
- Ethics: simulated victims only (speaker/tapper); no human subjects.

## Sources
- https://arxiv.org/pdf/2207.04914 (CERBERUS)
- https://arxiv.org/pdf/2302.13230 (CSIRO Data61 heterogeneous teams)
- https://algorithm.data61.csiro.au/how-team-csiros-data61-won-silver-at-the-robot-olympics
- https://arxiv.org/pdf/2504.13461v1.pdf (CoSTAR droppables, not read in full)
- https://arxiv.org/pdf/2301.00771v2 (MARBLE)
- https://spectrum.ieee.org/how-teams-are-solving-the-biggest-challenge-at-darpa-subt
- https://www.ibr.cs.tu-bs.de/papers/rottman-extremecom2013-demo.pdf
- https://www.emerald.com/insight/content/doi/10.1108/02602281211257551/full/html
- https://ieeexplore.ieee.org/document/9649987
- https://openaccess.wgtn.ac.nz/articles/thesis/Modelling_Wireless_Robots_for_Urban_Search_and_Rescue_in_Artificial_Rubble/16973620
- https://petapixel.com/2015/07/02/the-explorer-is-a-tactical-360-ball-camera-that-can-be-thrown-into-danger
- https://seedfund.nsf.gov/news/SquishyRobotics
- https://www.fastcompany.com/1678731/six-rescue-robots-that-could-save-your-life
- https://www.firehouse.com/rescue/technical-rescue/structural-collapse/product/10181928/con-space-communications-delsar-life-detector
- https://www.titech.ac.jp/english/news/2017/040159
- https://infoscience.epfl.ch/record/181795/files/Basiri.2012_IROS_Acoustic_localisation.pdf
- https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11172289
- https://arxiv.org/pdf/2305.15795
- https://repository.tudelft.nl/file/File_d18d2a91-3091-4fd2-9c16-8c56ca431293
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6650952
- https://ecasp.ece.iit.edu/publications/2012-present/EIT2026_96.pdf
- https://patents.google.com/patent/US10254114B2/en
- https://patents.google.com/patent/US10680662B2/en
- https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7400357
- https://iprsearch.ipindia.gov.in/PublicSearch/
- https://2027.ieee-icra.org/announcements/call-for-technical-papers/
- https://www.ieee-ras.org/events/category/important-dates/
- https://bhtc-2027.ieeebangalore.org/?p=36
