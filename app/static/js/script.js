/**
 * ResumeAI — Frontend Interactivity & API Integration
 * Pure Vanilla JavaScript (no external libraries).
 *
 * Handles:
 * - Navbar scroll state, active section highlighting & mobile menu toggle
 * - Drag-and-drop & click/keyboard PDF selection with validation (<= 5 MB)
 * - In-memory PDF upload & text extraction (`POST /api/resume/upload`)
 * - Rule-based structured info extraction (`POST /api/resume/extract`)
 * - Groq AI resume analysis & heuristic ATS score (`POST /api/resume/analyze`)
 * - Deterministic job description matching (`POST /api/jobs/match`)
 * - Live hero workspace status card sync, loading locks, clear & reset flows
 */

document.addEventListener("DOMContentLoaded", () => {
    const MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024; // 5 MB
    const MIN_JD_LENGTH = 30;
    const MAX_JD_LENGTH = 10000;
    const UPLOAD_ENDPOINT = "/api/resume/upload";
    const EXTRACT_INFO_ENDPOINT = "/api/resume/extract";
    const AI_ANALYZE_ENDPOINT = "/api/resume/analyze";
    const JOB_MATCH_ENDPOINT = "/api/jobs/match";

    // Navbar & mobile menu elements
    const navbar = document.getElementById("navbar");
    const menuToggle = document.getElementById("menuToggle");
    const mobileMenu = document.getElementById("mobileMenu");
    const mobileLinks = document.querySelectorAll(".mobile-nav-link, .mobile-menu .btn");
    const navLinks = document.querySelectorAll(".nav-link");
    const trackedSections = document.querySelectorAll("main section[id]");

    // Workspace form & upload elements
    const analyzerForm = document.getElementById("analyzerForm");
    const dropzone = document.getElementById("dropzone");
    const fileInput = document.getElementById("resumeFileInput");
    const selectedFileCard = document.getElementById("selectedFileCard");
    const selectedFileName = document.getElementById("selectedFileName");
    const selectedFileSize = document.getElementById("selectedFileSize");
    const removeFileBtn = document.getElementById("removeFileBtn");
    const fileError = document.getElementById("fileError");

    // Job description elements
    const jdTextarea = document.getElementById("jobDescription");
    const charCount = document.getElementById("charCount");
    const jdError = document.getElementById("jdError");
    const clearJdBtn = document.getElementById("clearJdBtn");

    // Submit & loading elements
    const analyzeBtn = document.getElementById("analyzeBtn");
    const analyzeBtnLabel = document.getElementById("analyzeBtnLabel");
    const analyzeBtnArrow = document.getElementById("analyzeBtnArrow");
    const uploadSpinner = document.getElementById("uploadSpinner");

    // Status & readiness elements
    const resumeReadiness = document.getElementById("resumeReadiness");
    const jdReadiness = document.getElementById("jdReadiness");
    const validationBanner = document.getElementById("validationBanner");
    const bannerTitle = document.getElementById("bannerTitle");
    const bannerMessage = document.getElementById("bannerMessage");

    // Extracted text preview elements
    const extractionPanel = document.getElementById("extractionPanel");
    const extractionFilename = document.getElementById("extractionFilename");
    const metaPageCount = document.getElementById("metaPageCount");
    const metaFileSize = document.getElementById("metaFileSize");
    const metaWordCount = document.getElementById("metaWordCount");
    const metaCharCount = document.getElementById("metaCharCount");
    const extractedTextPreview = document.getElementById("extractedTextPreview");
    const resetWorkspaceBtn = document.getElementById("resetWorkspaceBtn");

    // Phase 5: Structured resume info elements
    const extractInfoBtn = document.getElementById("extractInfoBtn");
    const extractInfoSpinner = document.getElementById("extractInfoSpinner");
    const extractInfoBtnLabel = document.getElementById("extractInfoBtnLabel");
    const structuredInfoPanel = document.getElementById("structuredInfoPanel");
    const structuredError = document.getElementById("structuredError");
    const personalInfoGrid = document.getElementById("personalInfoGrid");
    const technicalSkillsContainer = document.getElementById("technicalSkillsContainer");
    const softSkillsContainer = document.getElementById("softSkillsContainer");
    const educationContainer = document.getElementById("educationContainer");
    const experienceContainer = document.getElementById("experienceContainer");
    const projectsContainer = document.getElementById("projectsContainer");
    const extractionNotesBox = document.getElementById("extractionNotesBox");

    // Phase 6: AI analysis elements
    const aiAnalyzeBtn = document.getElementById("aiAnalyzeBtn");
    const aiAnalyzeSpinner = document.getElementById("aiAnalyzeSpinner");
    const aiAnalyzeBtnLabel = document.getElementById("aiAnalyzeBtnLabel");
    const aiAnalysisPanel = document.getElementById("aiAnalysisPanel");
    const aiModelMeta = document.getElementById("aiModelMeta");
    const aiAnalysisError = document.getElementById("aiAnalysisError");
    const aiAnalysisContent = document.getElementById("aiAnalysisContent");
    const atsScoreValue = document.getElementById("atsScoreValue");
    const atsScoreLabel = document.getElementById("atsScoreLabel");
    const atsProgressFill = document.getElementById("atsProgressFill");
    const atsBreakdownList = document.getElementById("atsBreakdownList");
    const atsDisclaimer = document.getElementById("atsDisclaimer");
    const aiSummaryText = document.getElementById("aiSummaryText");
    const aiStrengthsContainer = document.getElementById("aiStrengthsContainer");
    const aiWeaknessesContainer = document.getElementById("aiWeaknessesContainer");
    const aiSuggestionsContainer = document.getElementById("aiSuggestionsContainer");
    const aiMissingContainer = document.getElementById("aiMissingContainer");
    const aiTechSkillsContainer = document.getElementById("aiTechSkillsContainer");
    const aiSoftSkillsContainer = document.getElementById("aiSoftSkillsContainer");
    const aiEducationContainer = document.getElementById("aiEducationContainer");
    const aiExperienceContainer = document.getElementById("aiExperienceContainer");
    const aiProjectsContainer = document.getElementById("aiProjectsContainer");

    // Phase 7: Job description matching elements
    const matchJobBtn = document.getElementById("matchJobBtn");
    const matchJobSpinner = document.getElementById("matchJobSpinner");
    const matchJobBtnLabel = document.getElementById("matchJobBtnLabel");
    const jobMatchPanel = document.getElementById("jobMatchPanel");
    const jobMatchError = document.getElementById("jobMatchError");
    const jobMatchContent = document.getElementById("jobMatchContent");
    const matchScoreValue = document.getElementById("matchScoreValue");
    const matchScoreLabel = document.getElementById("matchScoreLabel");
    const matchProgressFill = document.getElementById("matchProgressFill");
    const matchBreakdownList = document.getElementById("matchBreakdownList");
    const matchDisclaimer = document.getElementById("matchDisclaimer");
    const matchingSkillsContainer = document.getElementById("matchingSkillsContainer");
    const missingSkillsContainer = document.getElementById("missingSkillsContainer");
    const matchedKeywordsContainer = document.getElementById("matchedKeywordsContainer");
    const missingKeywordsContainer = document.getElementById("missingKeywordsContainer");
    const matchExperienceNotice = document.getElementById("matchExperienceNotice");
    const matchSuggestionsContainer = document.getElementById("matchSuggestionsContainer");

    // Hero live status card elements (reflect real user actions only, no fake scores)
    const previewFileName = document.getElementById("previewFileName");
    const previewFileMeta = document.getElementById("previewFileMeta");
    const previewStatusPill = document.getElementById("previewStatusPill");
    const previewAtsValue = document.getElementById("previewAtsValue");
    const previewAtsHint = document.getElementById("previewAtsHint");
    const previewMatchValue = document.getElementById("previewMatchValue");
    const previewMatchHint = document.getElementById("previewMatchHint");
    const previewModPdf = document.getElementById("previewModPdf");
    const previewModStruct = document.getElementById("previewModStruct");
    const previewModAi = document.getElementById("previewModAi");
    const previewModMatch = document.getElementById("previewModMatch");

    // Local frontend state
    let selectedFile = null;
    let isUploading = false;
    let isExtractingInfo = false;
    let isAnalyzingAI = false;
    let isMatchingJob = false;
    let lastExtractionMetadata = null;
    let lastExtractedText = "";
    let lastParsedResume = null;
    let lastAtsSummary = null;
    let lastMatchSummary = null;

    function isAnyTaskRunning() {
        return isUploading || isExtractingInfo || isAnalyzingAI || isMatchingJob;
    }

    // ==================== Utilities ====================
    function formatFileSize(bytes) {
        if (bytes < 1024) {
            return `${bytes} B`;
        }
        if (bytes < 1024 * 1024) {
            return `${(bytes / 1024).toFixed(1)} KB`;
        }
        return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
    }

    function isPdfFile(file) {
        const lowerName = file.name.toLowerCase();
        const hasPdfExtension = lowerName.endsWith(".pdf");
        const hasValidMime =
            file.type === "" ||
            file.type === "application/pdf" ||
            file.type === "application/x-pdf" ||
            file.type === "application/octet-stream";
        return hasPdfExtension && hasValidMime;
    }

    function hideBanner() {
        validationBanner.hidden = true;
        validationBanner.classList.remove("is-error");
    }

    function showBanner(title, message, isError = false) {
        bannerTitle.textContent = title;
        bannerMessage.textContent = message;
        validationBanner.classList.toggle("is-error", isError);
        validationBanner.hidden = false;
    }

    function hideExtractionPanel() {
        lastExtractionMetadata = null;
        lastExtractedText = "";
        lastParsedResume = null;
        extractionPanel.hidden = true;
        extractionFilename.textContent = "";
        extractedTextPreview.textContent = "";
        metaPageCount.textContent = "—";
        metaFileSize.textContent = "—";
        metaWordCount.textContent = "—";
        metaCharCount.textContent = "—";
        hideStructuredPanel();
        hideJobMatchPanel();
    }

    function hideJobMatchPanel() {
        lastMatchSummary = null;
        jobMatchPanel.hidden = true;
        jobMatchContent.hidden = true;
        jobMatchError.hidden = true;
        jobMatchError.textContent = "";
        matchScoreValue.textContent = "—";
        matchScoreLabel.textContent = "—";
        matchProgressFill.style.width = "0%";
        matchBreakdownList.replaceChildren();
        matchDisclaimer.textContent = "";
        matchExperienceNotice.hidden = true;
        matchExperienceNotice.textContent = "";
        [
            matchingSkillsContainer,
            missingSkillsContainer,
            matchedKeywordsContainer,
            missingKeywordsContainer,
            matchSuggestionsContainer,
        ].forEach((el) => el.replaceChildren());
    }

    function setJobMatchLoading(loading) {
        isMatchingJob = loading;
        matchJobBtn.disabled = loading;
        analyzeBtn.disabled = loading;
        clearJdBtn.disabled = loading;
        removeFileBtn.disabled = loading;
        extractInfoBtn.disabled = loading;
        aiAnalyzeBtn.disabled = loading;
        resetWorkspaceBtn.disabled = loading;
        matchJobBtn.setAttribute("aria-busy", String(loading));
        matchJobSpinner.hidden = !loading;
        matchJobBtnLabel.textContent = loading ? "Matching..." : "Match My Resume";
    }

    function hideStructuredPanel() {
        structuredInfoPanel.hidden = true;
        structuredError.hidden = true;
        structuredError.textContent = "";
        personalInfoGrid.replaceChildren();
        technicalSkillsContainer.replaceChildren();
        softSkillsContainer.replaceChildren();
        educationContainer.replaceChildren();
        experienceContainer.replaceChildren();
        projectsContainer.replaceChildren();
        extractionNotesBox.replaceChildren();
        extractionNotesBox.hidden = true;
        hideAiPanel();
    }

    function hideAiPanel() {
        lastAtsSummary = null;
        aiAnalysisPanel.hidden = true;
        aiAnalysisContent.hidden = true;
        aiAnalysisError.hidden = true;
        aiAnalysisError.textContent = "";
        aiModelMeta.textContent = "Groq API · Evidence-based feedback";
        atsScoreValue.textContent = "—";
        atsScoreLabel.textContent = "—";
        atsProgressFill.style.width = "0%";
        atsBreakdownList.replaceChildren();
        atsDisclaimer.textContent = "";
        aiSummaryText.textContent = "";
        [
            aiStrengthsContainer,
            aiWeaknessesContainer,
            aiSuggestionsContainer,
            aiMissingContainer,
            aiTechSkillsContainer,
            aiSoftSkillsContainer,
            aiEducationContainer,
            aiExperienceContainer,
            aiProjectsContainer,
        ].forEach((el) => el.replaceChildren());
    }

    function setAiLoading(loading) {
        isAnalyzingAI = loading;
        aiAnalyzeBtn.disabled = loading;
        extractInfoBtn.disabled = loading;
        matchJobBtn.disabled = loading;
        analyzeBtn.disabled = loading;
        removeFileBtn.disabled = loading;
        resetWorkspaceBtn.disabled = loading;
        aiAnalyzeBtn.setAttribute("aria-busy", String(loading));
        aiAnalyzeSpinner.hidden = !loading;
        aiAnalyzeBtnLabel.textContent = loading ? "Analyzing..." : "Analyze Resume";
    }

    function setExtractInfoLoading(loading) {
        isExtractingInfo = loading;
        extractInfoBtn.disabled = loading;
        aiAnalyzeBtn.disabled = loading;
        matchJobBtn.disabled = loading;
        analyzeBtn.disabled = loading;
        removeFileBtn.disabled = loading;
        resetWorkspaceBtn.disabled = loading;
        extractInfoBtn.setAttribute("aria-busy", String(loading));
        extractInfoSpinner.hidden = !loading;
        extractInfoBtnLabel.textContent = loading ? "Parsing resume..." : "Extract Structured Info";
    }

    function setLoadingState(loading) {
        isUploading = loading;
        analyzeBtn.disabled = loading;
        matchJobBtn.disabled = loading;
        extractInfoBtn.disabled = loading;
        aiAnalyzeBtn.disabled = loading;
        removeFileBtn.disabled = loading;
        clearJdBtn.disabled = loading;
        resetWorkspaceBtn.disabled = loading;
        analyzeBtn.setAttribute("aria-busy", String(loading));
        uploadSpinner.hidden = !loading;
        analyzeBtnArrow.hidden = loading;
        analyzeBtnLabel.textContent = loading ? "Extracting text..." : "Extract PDF Text";
    }

    function setFieldError(errorEl, targetEl, message) {
        if (message) {
            errorEl.textContent = message;
            errorEl.hidden = false;
            targetEl.classList.add("has-error");
        } else {
            errorEl.textContent = "";
            errorEl.hidden = true;
            targetEl.classList.remove("has-error");
        }
    }

    function updateReadinessUI() {
        const hasValidResume = selectedFile !== null;
        const hasValidJd = jdTextarea.value.trim().length >= MIN_JD_LENGTH;

        resumeReadiness.classList.toggle("is-complete", hasValidResume);
        jdReadiness.classList.toggle("is-complete", hasValidJd);

        // Sync hero status card honestly with actual staged/completed state
        if (hasValidResume && lastExtractionMetadata) {
            previewFileName.textContent = selectedFile.name;
            previewFileMeta.textContent =
                `${formatFileSize(lastExtractionMetadata.size_bytes)} · ` +
                `${lastExtractionMetadata.page_count} page(s) extracted`;
            previewStatusPill.textContent = "Extracted";
            previewStatusPill.classList.remove("is-staged");
            previewStatusPill.classList.add("is-ready");
        } else if (hasValidResume) {
            previewFileName.textContent = selectedFile.name;
            previewFileMeta.textContent = `${formatFileSize(selectedFile.size)} · Ready to extract`;
            previewStatusPill.textContent = "Selected";
            previewStatusPill.classList.add("is-staged");
            previewStatusPill.classList.remove("is-ready");
        } else {
            previewFileName.textContent = "No resume selected yet";
            previewFileMeta.textContent = "Select a PDF below to begin";
            if (jdTextarea.value.trim().length > 0) {
                previewStatusPill.textContent = "In progress";
                previewStatusPill.classList.add("is-staged");
                previewStatusPill.classList.remove("is-ready");
            } else {
                previewStatusPill.textContent = "Waiting";
                previewStatusPill.classList.remove("is-staged", "is-ready");
            }
        }

        // Sync live metric tiles
        if (lastAtsSummary) {
            previewAtsValue.textContent = `${lastAtsSummary.score}/${lastAtsSummary.max_score}`;
            previewAtsValue.classList.add("is-populated");
            previewAtsHint.textContent = lastAtsSummary.label || "Heuristic estimate";
        } else {
            previewAtsValue.textContent = "—";
            previewAtsValue.classList.remove("is-populated");
            previewAtsHint.textContent = "Run Analyze Resume below";
        }

        if (lastMatchSummary) {
            previewMatchValue.textContent = `${lastMatchSummary.percentage}%`;
            previewMatchValue.classList.add("is-populated");
            previewMatchHint.textContent = lastMatchSummary.label || "Deterministic match";
        } else {
            previewMatchValue.textContent = "—";
            previewMatchValue.classList.remove("is-populated");
            previewMatchHint.textContent = "Paste JD & match below";
        }

        // Sync module chips
        const setModChip = (el, done) => {
            el.textContent = done ? "Done" : "Ready";
            el.classList.toggle("is-done", done);
        };
        setModChip(previewModPdf, Boolean(lastExtractionMetadata));
        setModChip(previewModStruct, Boolean(lastParsedResume));
        setModChip(previewModAi, Boolean(lastAtsSummary));
        setModChip(previewModMatch, Boolean(lastMatchSummary));
    }

    // ==================== 1. Navbar & Mobile Menu ====================
    function handleScroll() {
        navbar.classList.toggle("is-scrolled", window.scrollY > 12);
    }

    function setMobileMenuOpen(isOpen) {
        menuToggle.setAttribute("aria-expanded", String(isOpen));
        mobileMenu.hidden = !isOpen;
    }

    handleScroll();
    window.addEventListener("scroll", handleScroll, { passive: true });

    menuToggle.addEventListener("click", () => {
        const isCurrentlyOpen = menuToggle.getAttribute("aria-expanded") === "true";
        setMobileMenuOpen(!isCurrentlyOpen);
    });

    mobileLinks.forEach((link) => {
        link.addEventListener("click", () => setMobileMenuOpen(false));
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !mobileMenu.hidden) {
            setMobileMenuOpen(false);
            menuToggle.focus();
        }
    });

    window.addEventListener("resize", () => {
        if (window.innerWidth > 768 && !mobileMenu.hidden) {
            setMobileMenuOpen(false);
        }
    });

    if ("IntersectionObserver" in window && trackedSections.length > 0) {
        const observer = new IntersectionObserver(
            (entries) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        const activeId = entry.target.getAttribute("id");
                        navLinks.forEach((link) => {
                            const matches = link.getAttribute("href") === `#${activeId}`;
                            link.classList.toggle("is-active", matches);
                        });
                    }
                });
            },
            {
                rootMargin: "-35% 0px -55% 0px",
                threshold: 0,
            }
        );

        trackedSections.forEach((section) => observer.observe(section));
    }

    // ==================== 2. Resume PDF Selection & Validation ====================
    function applySelectedFile(file) {
        hideBanner();
        hideExtractionPanel();

        if (!file) {
            return;
        }

        if (!isPdfFile(file)) {
            clearSelectedFile(false);
            setFieldError(
                fileError,
                dropzone,
                "Invalid file type. Please upload a PDF file (.pdf) only."
            );
            return;
        }

        if (file.size === 0) {
            clearSelectedFile(false);
            setFieldError(
                fileError,
                dropzone,
                "The selected PDF appears to be empty. Please choose a valid resume file."
            );
            return;
        }

        if (file.size > MAX_FILE_SIZE_BYTES) {
            clearSelectedFile(false);
            setFieldError(
                fileError,
                dropzone,
                `File is too large (${formatFileSize(file.size)}). Maximum allowed size is 5 MB.`
            );
            return;
        }

        selectedFile = file;
        selectedFileName.textContent = file.name;
        selectedFileSize.textContent = `${formatFileSize(file.size)} · Ready to upload`;
        selectedFileCard.hidden = false;
        setFieldError(fileError, dropzone, "");
        updateReadinessUI();
    }

    function clearSelectedFile(clearError = true) {
        selectedFile = null;
        fileInput.value = "";
        selectedFileName.textContent = "";
        selectedFileSize.textContent = "";
        selectedFileCard.hidden = true;
        if (clearError) {
            setFieldError(fileError, dropzone, "");
        }
        hideBanner();
        hideExtractionPanel();
        updateReadinessUI();
    }

    dropzone.addEventListener("click", () => {
        if (!isAnyTaskRunning()) {
            fileInput.click();
        }
    });

    dropzone.addEventListener("keydown", (event) => {
        if ((event.key === "Enter" || event.key === " ") && !isAnyTaskRunning()) {
            event.preventDefault();
            fileInput.click();
        }
    });

    fileInput.addEventListener("change", () => {
        const file = fileInput.files && fileInput.files[0];
        if (file) {
            applySelectedFile(file);
        }
    });

    ["dragenter", "dragover"].forEach((eventName) => {
        dropzone.addEventListener(eventName, (event) => {
            event.preventDefault();
            event.stopPropagation();
            if (!isAnyTaskRunning()) {
                dropzone.classList.add("is-dragover");
            }
        });
    });

    ["dragleave", "dragend"].forEach((eventName) => {
        dropzone.addEventListener(eventName, (event) => {
            event.preventDefault();
            event.stopPropagation();
            if (!dropzone.contains(event.relatedTarget)) {
                dropzone.classList.remove("is-dragover");
            }
        });
    });

    dropzone.addEventListener("drop", (event) => {
        event.preventDefault();
        event.stopPropagation();
        dropzone.classList.remove("is-dragover");

        if (isAnyTaskRunning()) {
            return;
        }

        const droppedFiles = event.dataTransfer && event.dataTransfer.files;
        if (!droppedFiles || droppedFiles.length === 0) {
            return;
        }

        applySelectedFile(droppedFiles[0]);
    });

    window.addEventListener("dragover", (event) => {
        if (event.dataTransfer && Array.from(event.dataTransfer.types).includes("Files")) {
            event.preventDefault();
        }
    });
    window.addEventListener("drop", (event) => {
        if (!dropzone.contains(event.target)) {
            event.preventDefault();
        }
    });

    removeFileBtn.addEventListener("click", () => {
        clearSelectedFile(true);
        dropzone.focus();
    });

    // ==================== 3. Job Description Input ====================
    function updateCharacterCount() {
        const length = jdTextarea.value.length;
        charCount.textContent = `${length.toLocaleString()} / ${MAX_JD_LENGTH.toLocaleString()} characters`;
        charCount.classList.toggle("is-near-limit", length >= MAX_JD_LENGTH * 0.9);
    }

    jdTextarea.addEventListener("input", () => {
        updateCharacterCount();
        if (jdTextarea.value.trim().length >= MIN_JD_LENGTH && !jdError.hidden) {
            setFieldError(jdError, jdTextarea, "");
        }
        updateReadinessUI();
    });

    clearJdBtn.addEventListener("click", () => {
        jdTextarea.value = "";
        updateCharacterCount();
        setFieldError(jdError, jdTextarea, "");
        hideBanner();
        hideJobMatchPanel();
        updateReadinessUI();
        jdTextarea.focus();
    });

    resetWorkspaceBtn.addEventListener("click", () => {
        clearSelectedFile(true);
        jdTextarea.value = "";
        updateCharacterCount();
        setFieldError(jdError, jdTextarea, "");
        updateReadinessUI();
        dropzone.focus();
    });

    // ==================== 4. Upload & Extract via Flask API ====================
    async function uploadAndExtractPdf(file) {
        hideBanner();
        hideExtractionPanel();
        setFieldError(fileError, dropzone, "");
        setLoadingState(true);

        const formData = new FormData();
        formData.append("resume", file);

        try {
            const response = await fetch(UPLOAD_ENDPOINT, {
                method: "POST",
                body: formData,
            });

            let data = null;
            try {
                data = await response.json();
            } catch {
                throw new Error("The server returned an unexpected response.");
            }

            if (!response.ok || data.status !== "success") {
                const message =
                    (data && data.message) ||
                    "Failed to upload and extract text from the PDF.";
                setFieldError(fileError, dropzone, message);
                showBanner("Unable to process PDF", message, true);
                validationBanner.scrollIntoView({ behavior: "smooth", block: "nearest" });
                return;
            }

            // Populate real extracted text & metadata from backend
            const meta = data.metadata || {};
            lastExtractionMetadata = meta;
            lastExtractedText = data.extracted_text || "";

            selectedFileSize.textContent =
                `${formatFileSize(meta.size_bytes ?? file.size)} · ` +
                `${meta.page_count ?? 1} page(s) extracted`;

            extractionFilename.textContent = data.filename || file.name;
            metaPageCount.textContent = String(meta.page_count ?? "—");
            metaFileSize.textContent = formatFileSize(meta.size_bytes ?? file.size);
            metaWordCount.textContent = Number(meta.word_count ?? 0).toLocaleString();
            metaCharCount.textContent = Number(meta.character_count ?? 0).toLocaleString();
            extractedTextPreview.textContent = data.extracted_text || "";
            extractionPanel.hidden = false;

            showBanner(
                "PDF text extracted successfully",
                `Processed "${data.filename || file.name}" (${meta.page_count ?? 1} page(s), ` +
                    `${formatFileSize(meta.size_bytes ?? file.size)}) in memory. No file was saved to disk.`,
                false
            );
            updateReadinessUI();
            extractionPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } catch (error) {
            const message =
                error && error.message
                    ? error.message
                    : "Network error while contacting the server. Please check that Flask is running.";
            showBanner("Upload failed", message, true);
            validationBanner.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } finally {
            setLoadingState(false);
        }
    }

    // ==================== 5. Rule-Based Structured Extraction (Phase 5) ====================
    function makeEl(tag, className, text) {
        const el = document.createElement(tag);
        if (className) el.className = className;
        if (text !== undefined && text !== null) el.textContent = text;
        return el;
    }

    function renderPersonalInfo(info) {
        personalInfoGrid.replaceChildren();
        const uncertain = new Set(info.uncertain_fields || []);
        const fields = [
            { key: "name", label: "Candidate Name", isLink: false },
            { key: "email", label: "Email Address", isLink: false },
            { key: "phone", label: "Phone Number", isLink: false },
            { key: "location", label: "Location", isLink: false },
            { key: "linkedin_url", label: "LinkedIn", isLink: true },
            { key: "github_url", label: "GitHub", isLink: true },
        ];

        fields.forEach(({ key, label, isLink }) => {
            const wrapper = makeEl("div", "info-kv");
            const dt = makeEl("dt", "", label);
            if (info[key] && uncertain.has(key)) {
                dt.appendChild(makeEl("span", "uncertainty-badge", "Uncertain"));
            }

            const dd = makeEl("dd");
            const value = info[key];
            if (!value) {
                dd.className = "info-empty";
                dd.textContent = "Not detected";
            } else if (isLink && /^https?:\/\//i.test(value)) {
                const a = document.createElement("a");
                a.href = value;
                a.target = "_blank";
                a.rel = "noopener noreferrer";
                a.textContent = value;
                dd.appendChild(a);
            } else {
                dd.textContent = value;
            }

            wrapper.append(dt, dd);
            personalInfoGrid.appendChild(wrapper);
        });
    }

    function renderTagList(items, extraClass = "") {
        if (!items || items.length === 0) {
            return makeEl("p", "info-empty", "None detected");
        }
        const list = makeEl("div", "tag-list");
        items.forEach((item) => {
            list.appendChild(makeEl("span", `skill-tag ${extraClass}`.trim(), item));
        });
        return list;
    }

    function renderTechnicalSkills(skills) {
        technicalSkillsContainer.replaceChildren();
        const categories = [
            { key: "programming_languages", label: "Programming Languages" },
            { key: "web_technologies", label: "Web Technologies" },
            { key: "databases", label: "Databases" },
            { key: "frameworks_and_tools", label: "Frameworks & Tools" },
        ];

        categories.forEach(({ key, label }) => {
            const group = makeEl("div", "skill-group");
            group.appendChild(makeEl("span", "skill-group-label", label));
            group.appendChild(renderTagList(skills[key] || []));
            technicalSkillsContainer.appendChild(group);
        });
    }

    function renderEducation(entries) {
        educationContainer.replaceChildren();
        if (!entries || entries.length === 0) {
            educationContainer.appendChild(makeEl("p", "info-empty", "No education entries detected."));
            return;
        }
        const list = makeEl("div", "entry-list");
        entries.forEach((edu) => {
            const item = makeEl("div", "entry-item");
            const header = makeEl("div", "entry-header");
            header.appendChild(makeEl("span", "entry-title", edu.degree || "Degree not identified"));
            const badge = makeEl(
                "span",
                `confidence-badge ${edu.confidence === "medium" ? "is-medium" : ""}`.trim(),
                edu.confidence === "medium" ? "Uncertain" : "Detected"
            );
            header.appendChild(badge);
            item.appendChild(header);

            if (edu.institution) {
                item.appendChild(makeEl("p", "entry-sub", edu.institution));
            }
            if (edu.graduation_year) {
                const yearText = String(edu.graduation_year).trim();
                const alreadyInInstitution = edu.institution && edu.institution.includes(yearText);
                if (!alreadyInInstitution) {
                    item.appendChild(makeEl("p", "entry-sub", `Graduation: ${yearText}`));
                }
            }
            list.appendChild(item);
        });
        educationContainer.appendChild(list);
    }

    function renderExperience(entries, fresherStatus) {
        experienceContainer.replaceChildren();
        const isFresher = Boolean(fresherStatus && fresherStatus.is_fresher);

        if (!entries || entries.length === 0) {
            if (isFresher) {
                const wrap = makeEl("div", "entry-item");
                const header = makeEl("div", "entry-header");
                header.appendChild(makeEl("span", "entry-title", "No prior employment listed"));
                header.appendChild(makeEl("span", "confidence-badge", "Fresher / Entry-Level"));
                wrap.appendChild(header);

                const evidence = (fresherStatus.evidence && fresherStatus.evidence[0]) || "";
                if (evidence) {
                    wrap.appendChild(makeEl("p", "entry-sub", `Detected status: "${evidence}"`));
                }
                experienceContainer.appendChild(wrap);
            } else {
                experienceContainer.appendChild(
                    makeEl("p", "info-empty", "No work experience entries detected.")
                );
            }
            return;
        }

        if (isFresher) {
            const note = makeEl("p", "entry-sub", "Fresher / entry-level phrase also detected in resume.");
            experienceContainer.appendChild(note);
        }

        const list = makeEl("div", "entry-list");
        entries.forEach((exp) => {
            const item = makeEl("div", "entry-item");
            const header = makeEl("div", "entry-header");
            header.appendChild(makeEl("span", "entry-title", exp.title || "Job title not identified"));
            const badge = makeEl(
                "span",
                `confidence-badge ${exp.confidence === "medium" ? "is-medium" : ""}`.trim(),
                exp.confidence === "medium" ? "Uncertain" : "Detected"
            );
            header.appendChild(badge);
            item.appendChild(header);

            const subParts = [exp.company, exp.dates].filter(Boolean);
            if (subParts.length > 0) {
                item.appendChild(makeEl("p", "entry-sub", subParts.join(" · ")));
            }

            if (exp.descriptions && exp.descriptions.length > 0) {
                const ul = makeEl("ul", "entry-bullets");
                exp.descriptions.forEach((desc) => ul.appendChild(makeEl("li", "", desc)));
                item.appendChild(ul);
            }
            list.appendChild(item);
        });
        experienceContainer.appendChild(list);
    }

    function renderProjects(entries) {
        projectsContainer.replaceChildren();
        if (!entries || entries.length === 0) {
            projectsContainer.appendChild(makeEl("p", "info-empty", "No project entries detected."));
            return;
        }
        const list = makeEl("div", "entry-list");
        entries.forEach((proj) => {
            const item = makeEl("div", "entry-item");
            item.appendChild(makeEl("span", "entry-title", proj.name || "Project name not identified"));

            if (proj.descriptions && proj.descriptions.length > 0) {
                const ul = makeEl("ul", "entry-bullets");
                proj.descriptions.forEach((desc) => ul.appendChild(makeEl("li", "", desc)));
                item.appendChild(ul);
            }

            if (proj.technologies && proj.technologies.length > 0) {
                item.appendChild(renderTagList(proj.technologies));
            }
            list.appendChild(item);
        });
        projectsContainer.appendChild(list);
    }

    function renderNotes(notes) {
        extractionNotesBox.replaceChildren();
        if (!notes) {
            extractionNotesBox.hidden = true;
            return;
        }

        const detected = notes.sections_detected || [];
        const missing = notes.missing_sections || [];
        const uncertainTech = notes.uncertain_technical_skills || [];
        const uncertainSoft = notes.uncertain_soft_skills || [];

        extractionNotesBox.appendChild(
            makeEl(
                "p",
                "",
                `Sections detected: ${detected.length ? detected.join(", ") : "none (used full text fallback)"}. ` +
                    (missing.length ? `Not found: ${missing.join(", ")}.` : "")
            )
        );

        if (uncertainTech.length > 0 || uncertainSoft.length > 0) {
            const uncertainWrap = makeEl("div", "skill-group");
            uncertainWrap.appendChild(
                makeEl("span", "skill-group-label", "Uncertain mentions (ambiguous terms outside Skills section)")
            );
            uncertainWrap.appendChild(
                renderTagList([...uncertainTech, ...uncertainSoft], "is-uncertain")
            );
            extractionNotesBox.appendChild(uncertainWrap);
        }

        extractionNotesBox.hidden = false;
    }

    async function extractStructuredInfo() {
        if (isExtractingInfo || !lastExtractedText) {
            return;
        }

        structuredError.hidden = true;
        structuredError.textContent = "";
        setExtractInfoLoading(true);

        try {
            const response = await fetch(EXTRACT_INFO_ENDPOINT, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: lastExtractedText }),
            });

            let data = null;
            try {
                data = await response.json();
            } catch {
                throw new Error("The server returned an unexpected response. Please try again.");
            }
            if (!response.ok || data.status !== "success") {
                const msg = (data && data.message) || "Failed to extract structured resume information.";
                structuredError.textContent = msg;
                structuredError.hidden = false;
                structuredInfoPanel.hidden = false;
                return;
            }

            const parsed = data.data || {};
            lastParsedResume = parsed;
            renderPersonalInfo(parsed.personal_info || {});
            renderTechnicalSkills(parsed.technical_skills || {});
            softSkillsContainer.replaceChildren(renderTagList(parsed.soft_skills || [], "is-soft"));
            renderEducation(parsed.education || []);
            renderExperience(parsed.work_experience || [], parsed.fresher_status || null);
            renderProjects(parsed.projects || []);
            renderNotes(parsed.extraction_notes || null);

            updateReadinessUI();
            structuredInfoPanel.hidden = false;
            structuredInfoPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } catch (error) {
            structuredError.textContent =
                (error && error.message) || "Network error while extracting structured information.";
            structuredError.hidden = false;
            structuredInfoPanel.hidden = false;
        } finally {
            setExtractInfoLoading(false);
        }
    }

    extractInfoBtn.addEventListener("click", extractStructuredInfo);

    // ==================== 6. AI-Powered Resume Analysis (Phase 6) ====================
    function renderBulletList(container, items, emptyMessage) {
        container.replaceChildren();
        if (!items || items.length === 0) {
            container.appendChild(makeEl("p", "info-empty", emptyMessage));
            return;
        }
        const ul = makeEl("ul", "entry-bullets");
        items.forEach((entry) => ul.appendChild(makeEl("li", "", entry)));
        container.appendChild(ul);
    }

    function renderAtsHeuristic(ats) {
        const score = Number(ats.score ?? 0);
        const maxScore = Number(ats.max_score ?? 100);
        const pct = Math.max(0, Math.min(100, (score / maxScore) * 100));

        atsScoreValue.textContent = String(score);
        atsScoreLabel.textContent = ats.label || "Estimated";
        atsProgressFill.style.width = `${pct}%`;
        atsDisclaimer.textContent = ats.disclaimer || "";

        atsBreakdownList.replaceChildren();
        (ats.breakdown || []).forEach((row) => {
            const box = makeEl("div", "ats-breakdown-item");
            const top = makeEl("div", "ats-breakdown-top");
            top.appendChild(makeEl("span", "", row.category || ""));
            top.appendChild(makeEl("span", "ats-breakdown-pts", `${row.score} / ${row.max_score}`));
            box.appendChild(top);
            if (row.notes) {
                box.appendChild(makeEl("p", "ats-breakdown-note", row.notes));
            }
            atsBreakdownList.appendChild(box);
        });
    }

    async function runAiAnalysis() {
        if (isAnalyzingAI || !lastExtractedText) {
            return;
        }

        aiAnalysisError.hidden = true;
        aiAnalysisError.textContent = "";
        aiAnalysisContent.hidden = true;
        aiAnalysisPanel.hidden = false;
        setAiLoading(true);

        try {
            const response = await fetch(AI_ANALYZE_ENDPOINT, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: lastExtractedText }),
            });

            let data = null;
            try {
                data = await response.json();
            } catch {
                throw new Error("The server returned an unexpected response.");
            }

            if (!response.ok || data.status !== "success") {
                const msg = (data && data.message) || "AI resume analysis failed. Please try again.";
                aiAnalysisError.textContent = msg;
                aiAnalysisError.hidden = false;
                aiAnalysisPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
                return;
            }

            const modelName = data.model || "Groq";
            aiModelMeta.textContent = `Model: ${modelName} · Evidence-based AI analysis + heuristic estimate`;

            const atsData = data.ats_heuristic || {};
            renderAtsHeuristic(atsData);
            lastAtsSummary = {
                score: Number(atsData.score ?? 0),
                max_score: Number(atsData.max_score ?? 100),
                label: atsData.label || "Heuristic estimate",
            };
            updateReadinessUI();

            const analysis = data.analysis || {};
            aiSummaryText.textContent = analysis.professional_summary || "";
            renderBulletList(aiStrengthsContainer, analysis.strengths, "No specific strengths noted.");
            renderBulletList(aiWeaknessesContainer, analysis.weaknesses, "No specific weaknesses noted.");
            renderBulletList(
                aiSuggestionsContainer,
                analysis.improvement_suggestions,
                "No improvement suggestions returned."
            );
            renderBulletList(aiMissingContainer, analysis.missing_sections, "No missing sections reported.");
            aiTechSkillsContainer.replaceChildren(renderTagList(analysis.technical_skills || []));
            aiSoftSkillsContainer.replaceChildren(renderTagList(analysis.soft_skills || [], "is-soft"));
            renderBulletList(aiEducationContainer, analysis.education, "No education entries found.");
            renderBulletList(
                aiExperienceContainer,
                analysis.work_experience,
                "No employment experience found."
            );
            renderBulletList(aiProjectsContainer, analysis.projects, "No project entries found.");

            aiAnalysisContent.hidden = false;
            aiAnalysisPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } catch (error) {
            aiAnalysisError.textContent =
                (error && error.message) ||
                "Network error while contacting the server. Check that Flask is running.";
            aiAnalysisError.hidden = false;
            aiAnalysisPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } finally {
            setAiLoading(false);
        }
    }

    aiAnalyzeBtn.addEventListener("click", runAiAnalysis);

    // ==================== 7. Job Description Matching (Phase 7) ====================
    async function runJobMatch() {
        if (isMatchingJob) {
            return;
        }

        const trimmedJd = jdTextarea.value.trim();
        let hasInputError = false;

        if (!lastExtractedText) {
            setFieldError(
                fileError,
                dropzone,
                "Please upload and extract your PDF resume before matching a job description."
            );
            hasInputError = true;
        }

        if (trimmedJd.length === 0) {
            setFieldError(
                jdError,
                jdTextarea,
                "Please paste a job description before clicking Match My Resume."
            );
            if (!hasInputError) {
                jdTextarea.focus();
            }
            hasInputError = true;
        } else if (trimmedJd.length < MIN_JD_LENGTH) {
            setFieldError(
                jdError,
                jdTextarea,
                `Job description is too short (${trimmedJd.length} characters). Please enter at least ${MIN_JD_LENGTH} characters.`
            );
            if (!hasInputError) {
                jdTextarea.focus();
            }
            hasInputError = true;
        } else {
            setFieldError(jdError, jdTextarea, "");
        }

        if (hasInputError) {
            return;
        }

        hideJobMatchPanel();
        jobMatchPanel.hidden = false;
        setJobMatchLoading(true);

        try {
            const payload = {
                resume_text: lastExtractedText,
                job_description: trimmedJd,
            };
            if (lastParsedResume) {
                payload.parsed_resume = lastParsedResume;
            }

            const response = await fetch(JOB_MATCH_ENDPOINT, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });

            let data = null;
            try {
                data = await response.json();
            } catch {
                throw new Error("The server returned an unexpected response.");
            }

            if (!response.ok || data.status !== "success") {
                jobMatchError.textContent =
                    (data && data.message) || "Job description matching failed. Please try again.";
                jobMatchError.hidden = false;
                jobMatchPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
                return;
            }

            const result = data.data || {};
            const pct = Math.max(0, Math.min(100, Number(result.match_percentage ?? 0)));
            lastMatchSummary = {
                percentage: pct,
                label: result.match_label || "Match Result",
            };
            matchScoreValue.textContent = String(pct);
            matchScoreLabel.textContent = result.match_label || "Match Result";
            matchProgressFill.style.width = `${pct}%`;
            updateReadinessUI();

            // Render transparent score breakdown
            matchBreakdownList.replaceChildren();
            Object.values(result.score_breakdown || {}).forEach((row) => {
                if (!row || !row.weight) return;
                const box = makeEl("div", "ats-breakdown-item");
                const top = makeEl("div", "ats-breakdown-top");
                top.appendChild(makeEl("span", "", `${row.label} (${row.weight}%)`));
                top.appendChild(
                    makeEl("span", "ats-breakdown-pts", `${row.matched}/${row.total} (${row.percentage}%)`)
                );
                box.appendChild(top);
                matchBreakdownList.appendChild(box);
            });

            const notes = result.notes || {};
            matchDisclaimer.textContent = notes.disclaimer || "";

            const matchingAll = (result.matching_skills && result.matching_skills.all) || [];
            const missingAll = (result.missing_skills && result.missing_skills.all) || [];
            matchingSkillsContainer.replaceChildren(
                matchingAll.length
                    ? renderTagList(matchingAll, "is-matched")
                    : makeEl("p", "info-empty", "No matching skills identified.")
            );
            missingSkillsContainer.replaceChildren(
                missingAll.length
                    ? renderTagList(missingAll, "is-missing")
                    : makeEl("p", "info-empty", "No missing skills detected.")
            );

            const matchedKw = result.matched_keywords || [];
            const missingKw = result.missing_keywords || [];
            matchedKeywordsContainer.replaceChildren(
                matchedKw.length
                    ? renderTagList(matchedKw, "is-matched")
                    : makeEl("p", "info-empty", "No matching keywords found.")
            );
            missingKeywordsContainer.replaceChildren(
                missingKw.length
                    ? renderTagList(missingKw, "is-missing")
                    : makeEl("p", "info-empty", "No missing keywords found.")
            );

            if (notes.experience_notice) {
                matchExperienceNotice.textContent = notes.experience_notice;
                matchExperienceNotice.hidden = false;
            } else {
                matchExperienceNotice.hidden = true;
            }

            renderBulletList(
                matchSuggestionsContainer,
                result.improvement_suggestions || [],
                "No suggestions generated."
            );

            jobMatchContent.hidden = false;
            jobMatchPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } catch (error) {
            jobMatchError.textContent =
                (error && error.message) ||
                "Network error while matching job description. Check that Flask is running.";
            jobMatchError.hidden = false;
            jobMatchPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } finally {
            setJobMatchLoading(false);
        }
    }

    matchJobBtn.addEventListener("click", runJobMatch);

    analyzerForm.addEventListener("submit", (event) => {
        event.preventDefault();
        if (isAnyTaskRunning()) {
            return;
        }

        // Validate PDF file (required for Phase 4 extraction)
        if (!selectedFile) {
            hideBanner();
            setFieldError(
                fileError,
                dropzone,
                "Please select or drop a valid PDF resume (max 5 MB) before extracting text."
            );
            dropzone.focus();
            return;
        }

        // Job description is optional during Phase 4 text extraction,
        // but warn clearly only if the user typed something too short
        const trimmedJd = jdTextarea.value.trim();
        if (trimmedJd.length > 0 && trimmedJd.length < MIN_JD_LENGTH) {
            setFieldError(
                jdError,
                jdTextarea,
                `Job description looks short (${trimmedJd.length} chars). Add at least ${MIN_JD_LENGTH} chars or leave it blank for now.`
            );
        } else {
            setFieldError(jdError, jdTextarea, "");
        }

        uploadAndExtractPdf(selectedFile);
    });

    // Initialize UI state on page load
    updateCharacterCount();
    updateReadinessUI();
});
