// AutoAssist - Client Interaction & System Integration JavaScript
document.addEventListener("DOMContentLoaded", () => {
    // 1. Auto-dismiss flash alerts after 5 seconds
    const alerts = document.querySelectorAll(".alert-dismissible");
    alerts.forEach((alert) => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 5000);
    });

    // 2. Initialize Bootstrap Tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.forEach((tooltipTriggerEl) => {
        new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // 3. Form submission button loading state (prevent double submissions)
    const forms = document.querySelectorAll("form:not([data-no-loading])");
    forms.forEach((form) => {
        form.addEventListener("submit", (e) => {
            // Only trigger if form is valid
            if (form.checkValidity && !form.checkValidity()) {
                return;
            }
            const submitBtn = form.querySelector('button[type="submit"]:not([data-no-loading])');
            if (submitBtn && !submitBtn.disabled) {
                const originalText = submitBtn.innerHTML;
                submitBtn.disabled = true;
                submitBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Processing...`;
                
                // Safety timeout: re-enable after 8s in case response doesn't navigate
                setTimeout(() => {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = originalText;
                }, 8000);
            }
        });
    });

    // 4. Quick Table Client Search Filter (for elements with data-table-filter)
    const filterInputs = document.querySelectorAll("[data-table-filter]");
    filterInputs.forEach((input) => {
        input.addEventListener("input", (e) => {
            const targetTableId = input.getAttribute("data-table-filter");
            const filterValue = e.target.value.toLowerCase();
            const table = document.getElementById(targetTableId);
            if (!table) return;

            const rows = table.querySelectorAll("tbody tr");
            rows.forEach((row) => {
                const text = row.textContent.toLowerCase();
                if (text.includes(filterValue)) {
                    row.style.display = "";
                } else {
                    row.style.display = "none";
                }
            });
        });
    });
});

/**
 * Shared Cascading Vehicle Category -> Brand -> Model -> Fuel selector
 * driven by AutoAssist's centralized vehicle_catalog JSON payload.
 */
window.initAutoAssistVehicleSelector = function (cfg) {
    const {
        catalogData,
        categoryInputs,
        categorySelect,
        brandSelect,
        modelSelect,
        customBrandWrap,
        customBrandInput,
        customModelWrap,
        customModelInput,
        fuelSelect,
        initialCategory,
        initialBrand,
        initialModel,
        initialFuel,
        onCategoryChange
    } = cfg;

    if (!catalogData || !brandSelect || !modelSelect) return;

    const catalog = catalogData.catalog || {};
    const fuelByCategory = catalogData.fuel_types || {};

    function getSelectedCategory() {
        if (categorySelect) return categorySelect.value || "Car";
        if (categoryInputs && categoryInputs.length) {
            for (const el of categoryInputs) {
                if (el.checked) return el.value;
            }
        }
        return "Car";
    }

    function setSelectedCategory(val) {
        if (categorySelect) {
            categorySelect.value = val;
        }
        if (categoryInputs && categoryInputs.length) {
            for (const el of categoryInputs) {
                el.checked = (el.value === val);
            }
        }
    }

    function toggleCustom(wrap, input, show) {
        if (!wrap || !input) return;
        wrap.style.display = show ? "" : "none";
        input.required = !!show;
        if (!show) input.value = "";
    }

    function populateFuels(category, preserveFuel) {
        if (!fuelSelect) return;
        const allowed = fuelByCategory[category] || ["Petrol", "Diesel", "CNG", "LPG"];
        const currentVal = preserveFuel || fuelSelect.value || allowed[0];
        fuelSelect.innerHTML = "";
        allowed.forEach((ft) => {
            const opt = document.createElement("option");
            opt.value = ft;
            opt.textContent = ft;
            if (ft === currentVal) opt.selected = true;
            fuelSelect.appendChild(opt);
        });
        // Preserve legacy fuel value on edit if not in standard list
        if (preserveFuel && !allowed.includes(preserveFuel)) {
            const legacyOpt = document.createElement("option");
            legacyOpt.value = preserveFuel;
            legacyOpt.textContent = preserveFuel;
            legacyOpt.selected = true;
            fuelSelect.appendChild(legacyOpt);
        }
        if (!fuelSelect.value && fuelSelect.options.length > 0) {
            fuelSelect.options[0].selected = true;
        }
    }

    function populateModels(category, brandVal, preserveModel) {
        modelSelect.innerHTML = "";
        const ph = document.createElement("option");
        ph.value = "";
        ph.disabled = true;
        ph.selected = true;
        ph.textContent = "-- Select Model --";
        modelSelect.appendChild(ph);

        if (brandVal === "__other__") {
            const otherOpt = document.createElement("option");
            otherOpt.value = "__other__";
            otherOpt.textContent = "Custom Model (Enter Below)";
            otherOpt.selected = true;
            modelSelect.appendChild(otherOpt);
            toggleCustom(customModelWrap, customModelInput, true);
            if (preserveModel && customModelInput) customModelInput.value = preserveModel;
            return;
        }

        const catBrands = catalog[category] || {};
        const modelsList = catBrands[brandVal] || [];
        let matched = false;

        modelsList.forEach((item) => {
            const opt = document.createElement("option");
            opt.value = item.model;
            opt.textContent = item.type ? `${item.model} (${item.type})` : item.model;
            if (preserveModel && item.model.toLowerCase() === preserveModel.toLowerCase()) {
                opt.selected = true;
                matched = true;
            }
            modelSelect.appendChild(opt);
        });

        const otherOpt = document.createElement("option");
        otherOpt.value = "__other__";
        otherOpt.textContent = "Other Model (Specify)";
        modelSelect.appendChild(otherOpt);

        if (preserveModel && !matched && preserveModel !== "__other__") {
            otherOpt.selected = true;
            toggleCustom(customModelWrap, customModelInput, true);
            if (customModelInput) customModelInput.value = preserveModel;
        } else {
            toggleCustom(customModelWrap, customModelInput, false);
        }
    }

    function populateBrands(category, preserveBrand, preserveModel) {
        brandSelect.innerHTML = "";
        const ph = document.createElement("option");
        ph.value = "";
        ph.disabled = true;
        ph.selected = true;
        ph.textContent = category === "Two-Wheeler" ? "-- Select Bike / Scooter Brand --" : "-- Select Car Brand --";
        brandSelect.appendChild(ph);

        const catBrands = catalog[category] || {};
        let matchedBrand = "";

        Object.keys(catBrands).forEach((bName) => {
            const opt = document.createElement("option");
            opt.value = bName;
            opt.textContent = bName;
            if (preserveBrand && bName.toLowerCase() === preserveBrand.toLowerCase()) {
                opt.selected = true;
                matchedBrand = bName;
            }
            brandSelect.appendChild(opt);
        });

        const otherBrandOpt = document.createElement("option");
        otherBrandOpt.value = "__other__";
        otherBrandOpt.textContent = "Other Brand (Specify)";
        brandSelect.appendChild(otherBrandOpt);

        if (preserveBrand && !matchedBrand && preserveBrand !== "__other__") {
            otherBrandOpt.selected = true;
            toggleCustom(customBrandWrap, customBrandInput, true);
            if (customBrandInput) customBrandInput.value = preserveBrand;
            populateModels(category, "__other__", preserveModel);
        } else if (matchedBrand) {
            toggleCustom(customBrandWrap, customBrandInput, false);
            populateModels(category, matchedBrand, preserveModel);
        } else {
            toggleCustom(customBrandWrap, customBrandInput, false);
            populateModels(category, "", "");
        }
    }

    function handleCategorySwitch(preserveFuel, preserveBrand, preserveModel) {
        const cat = getSelectedCategory();
        populateFuels(cat, preserveFuel);
        populateBrands(cat, preserveBrand, preserveModel);
        if (typeof onCategoryChange === "function") {
            onCategoryChange(cat);
        }
    }

    if (categorySelect) {
        categorySelect.addEventListener("change", () => handleCategorySwitch(null, null, null));
    }
    if (categoryInputs && categoryInputs.length) {
        categoryInputs.forEach((el) => {
            el.addEventListener("change", () => handleCategorySwitch(null, null, null));
        });
    }

    brandSelect.addEventListener("change", () => {
        const bVal = brandSelect.value;
        const cat = getSelectedCategory();
        if (bVal === "__other__") {
            toggleCustom(customBrandWrap, customBrandInput, true);
            populateModels(cat, "__other__", "");
        } else {
            toggleCustom(customBrandWrap, customBrandInput, false);
            populateModels(cat, bVal, "");
        }
    });

    modelSelect.addEventListener("change", () => {
        if (modelSelect.value === "__other__") {
            toggleCustom(customModelWrap, customModelInput, true);
        } else {
            toggleCustom(customModelWrap, customModelInput, false);
        }
    });

    // Initial hydration
    if (initialCategory) {
        setSelectedCategory(initialCategory);
    }
    handleCategorySwitch(initialFuel || null, initialBrand || null, initialModel || null);
};
