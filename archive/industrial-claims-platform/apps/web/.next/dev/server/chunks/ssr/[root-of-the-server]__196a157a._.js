module.exports = [
"[externals]/next/dist/compiled/next-server/app-page-turbo.runtime.dev.js [external] (next/dist/compiled/next-server/app-page-turbo.runtime.dev.js, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("next/dist/compiled/next-server/app-page-turbo.runtime.dev.js", () => require("next/dist/compiled/next-server/app-page-turbo.runtime.dev.js"));

module.exports = mod;
}),
"[project]/industrial-claims-platform/apps/web/src/constants/categories.ts [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "DEFAULT_CATEGORY",
    ()=>DEFAULT_CATEGORY,
    "DEFECT_CATEGORIES",
    ()=>DEFECT_CATEGORIES
]);
const DEFECT_CATEGORIES = [
    {
        id: 0,
        name: 'Bumper_Damage',
        label: 'Dommage pare-chocs',
        color: '#EF4444',
        keywords: [
            'pare-chocs',
            'bumper',
            'choc',
            'avant',
            'arrière',
            'impact',
            'cabossé',
            'enfoncé'
        ]
    },
    {
        id: 1,
        name: 'Glass_Crack',
        label: 'Bris de vitre',
        color: '#3B82F6',
        keywords: [
            'vitre',
            'verre',
            'pare-brise',
            'fenêtre',
            'cassé',
            'fissuré',
            'éclat',
            'impact',
            'caillou'
        ]
    },
    {
        id: 2,
        name: 'Scratch',
        label: 'Rayure',
        color: '#F59E0B',
        keywords: [
            'rayure',
            'rayé',
            'griffure',
            'éraflure',
            'grattage',
            'clé',
            'frotté'
        ]
    },
    {
        id: 3,
        name: 'Dent',
        label: 'Enfoncement',
        color: '#8B5CF6',
        keywords: [
            'bosse',
            'enfoncement',
            'creux',
            'déformé',
            'cabossé',
            'grêle'
        ]
    },
    {
        id: 4,
        name: 'Paint_Damage',
        label: 'Dommage peinture',
        color: '#10B981',
        keywords: [
            'peinture',
            'écaillé',
            'décoloré',
            'rouille',
            'oxydé',
            'cloqué',
            'vernis'
        ]
    },
    {
        id: 5,
        name: 'Light_Damage',
        label: 'Phare/Feu endommagé',
        color: '#EC4899',
        keywords: [
            'phare',
            'feu',
            'clignotant',
            'optique',
            'ampoule',
            'led',
            'éclairage'
        ]
    },
    {
        id: 6,
        name: 'Mirror_Damage',
        label: 'Rétroviseur endommagé',
        color: '#06B6D4',
        keywords: [
            'rétroviseur',
            'miroir',
            'glace',
            'coque'
        ]
    },
    {
        id: 7,
        name: 'Tire_Damage',
        label: 'Pneu endommagé',
        color: '#64748B',
        keywords: [
            'pneu',
            'roue',
            'jante',
            'crevé',
            'usé',
            'déchiré',
            'flanc'
        ]
    }
];
const DEFAULT_CATEGORY = {
    id: 99,
    name: 'Other_Damage',
    label: 'Autre dommage',
    color: '#6B7280',
    keywords: []
};
}),
"[project]/industrial-claims-platform/apps/web/src/utils/yoloConverter.ts [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "convertToYoloFormat",
    ()=>convertToYoloFormat,
    "displayToNaturalCoords",
    ()=>displayToNaturalCoords,
    "generateYoloString",
    ()=>generateYoloString,
    "simulateNLPClassification",
    ()=>simulateNLPClassification
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$constants$2f$categories$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/src/constants/categories.ts [app-ssr] (ecmascript)");
;
/**
 * Limite une valeur entre un minimum et un maximum
 */ function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
}
/**
 * Arrondit un nombre à un nombre spécifique de décimales
 */ function roundToDecimals(value, decimals) {
    const factor = Math.pow(10, decimals);
    return Math.round(value * factor) / factor;
}
function convertToYoloFormat(rawBox, imageDimensions, classId) {
    // IMPORTANT: On utilise les dimensions NATURELLES de l'image
    // pour garantir des coordonnées correctes même si l'image est redimensionnée en CSS
    const { naturalWidth, naturalHeight } = imageDimensions;
    // Calcul du centre de la bounding box
    // Le point (x, y) est le coin haut-gauche, on ajoute la moitié des dimensions
    const centerX = rawBox.x + rawBox.width / 2;
    const centerY = rawBox.y + rawBox.height / 2;
    // Normalisation entre 0 et 1 en divisant par les dimensions de l'image
    const x_center = clamp(centerX / naturalWidth, 0, 1);
    const y_center = clamp(centerY / naturalHeight, 0, 1);
    const width = clamp(rawBox.width / naturalWidth, 0, 1);
    const height = clamp(rawBox.height / naturalHeight, 0, 1);
    return {
        class_id: classId,
        x_center: roundToDecimals(x_center, 6),
        y_center: roundToDecimals(y_center, 6),
        width: roundToDecimals(width, 6),
        height: roundToDecimals(height, 6)
    };
}
function displayToNaturalCoords(displayCoords, imageDimensions) {
    const { naturalWidth, naturalHeight, displayWidth, displayHeight } = imageDimensions;
    // Calcul du ratio entre les dimensions naturelles et affichées
    const scaleX = naturalWidth / displayWidth;
    const scaleY = naturalHeight / displayHeight;
    return {
        x: displayCoords.x * scaleX,
        y: displayCoords.y * scaleY,
        width: displayCoords.width * scaleX,
        height: displayCoords.height * scaleY
    };
}
function generateYoloString(annotation) {
    return `${annotation.class_id} ${annotation.x_center} ${annotation.y_center} ${annotation.width} ${annotation.height}`;
}
function simulateNLPClassification(description) {
    if (!description || description.trim().length < 3) {
        return {
            category: null,
            confidence: 0
        };
    }
    const normalizedText = description.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    let bestMatch = null;
    let bestScore = 0;
    for (const category of __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$constants$2f$categories$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["DEFECT_CATEGORIES"]){
        let score = 0;
        let matchCount = 0;
        for (const keyword of category.keywords){
            const normalizedKeyword = keyword.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
            if (normalizedText.includes(normalizedKeyword)) {
                score += keyword.length; // Les mots-clés plus longs ont plus de poids
                matchCount++;
            }
        }
        // Bonus pour plusieurs correspondances
        if (matchCount > 1) {
            score *= 1 + matchCount * 0.2;
        }
        if (score > bestScore) {
            bestScore = score;
            bestMatch = category;
        }
    }
    // Calcul d'un score de confiance simulé (entre 0.5 et 0.95)
    const confidence = bestMatch ? Math.min(0.95, 0.5 + bestScore / 50) : 0;
    return {
        category: bestMatch || __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$constants$2f$categories$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["DEFAULT_CATEGORY"],
        confidence: roundToDecimals(confidence, 2)
    };
}
}),
"[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "default",
    ()=>BoundingBoxCanvas
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/next/dist/server/route-modules/app-page/vendored/ssr/react-jsx-dev-runtime.js [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/next/dist/server/route-modules/app-page/vendored/ssr/react.js [app-ssr] (ecmascript)");
'use client';
;
;
function BoundingBoxCanvas({ imageUrl, predictedCategory, onBoxDrawn, onImageLoaded }) {
    const containerRef = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useRef"])(null);
    const imageRef = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useRef"])(null);
    const [isDrawing, setIsDrawing] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(false);
    const [startPoint, setStartPoint] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [currentBox, setCurrentBox] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [drawnBox, setDrawnBox] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [imageDimensions, setImageDimensions] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    /**
   * Récupère les coordonnées relatives à l'image depuis un événement souris/touch
   * Prend en compte le décalage du conteneur et le scroll
   */ const getRelativeCoords = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])((clientX, clientY)=>{
        if (!imageRef.current) return null;
        const rect = imageRef.current.getBoundingClientRect();
        const x = clientX - rect.left;
        const y = clientY - rect.top;
        // S'assurer que les coordonnées sont dans les limites de l'image
        return {
            x: Math.max(0, Math.min(x, rect.width)),
            y: Math.max(0, Math.min(y, rect.height))
        };
    }, []);
    /**
   * Gestion du chargement de l'image
   * Capture les dimensions naturelles et d'affichage
   */ const handleImageLoad = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])(()=>{
        if (!imageRef.current) return;
        const img = imageRef.current;
        const dimensions = {
            naturalWidth: img.naturalWidth,
            naturalHeight: img.naturalHeight,
            displayWidth: img.clientWidth,
            displayHeight: img.clientHeight
        };
        setImageDimensions(dimensions);
        onImageLoaded(dimensions);
    }, [
        onImageLoaded
    ]);
    /**
   * Mise à jour des dimensions lors du redimensionnement de la fenêtre
   */ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useEffect"])(()=>{
        const handleResize = ()=>{
            if (imageRef.current) {
                const img = imageRef.current;
                setImageDimensions((prev)=>prev ? {
                        ...prev,
                        displayWidth: img.clientWidth,
                        displayHeight: img.clientHeight
                    } : null);
            }
        };
        window.addEventListener('resize', handleResize);
        return ()=>window.removeEventListener('resize', handleResize);
    }, []);
    // ========== Gestion des événements souris ==========
    const handleMouseDown = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])((e)=>{
        e.preventDefault();
        const coords = getRelativeCoords(e.clientX, e.clientY);
        if (!coords) return;
        setIsDrawing(true);
        setStartPoint(coords);
        setCurrentBox(null);
        setDrawnBox(null);
    }, [
        getRelativeCoords
    ]);
    const handleMouseMove = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])((e)=>{
        if (!isDrawing || !startPoint) return;
        const coords = getRelativeCoords(e.clientX, e.clientY);
        if (!coords) return;
        // Calcul de la bounding box (gère les directions de dessin inverses)
        const box = {
            x: Math.min(startPoint.x, coords.x),
            y: Math.min(startPoint.y, coords.y),
            width: Math.abs(coords.x - startPoint.x),
            height: Math.abs(coords.y - startPoint.y)
        };
        setCurrentBox(box);
    }, [
        isDrawing,
        startPoint,
        getRelativeCoords
    ]);
    const handleMouseUp = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])(()=>{
        if (!isDrawing || !currentBox || !imageDimensions) {
            setIsDrawing(false);
            return;
        }
        // Validation: la boîte doit avoir une taille minimale
        if (currentBox.width > 10 && currentBox.height > 10) {
            setDrawnBox(currentBox);
            onBoxDrawn(currentBox, imageDimensions);
        }
        setIsDrawing(false);
        setStartPoint(null);
        setCurrentBox(null);
    }, [
        isDrawing,
        currentBox,
        imageDimensions,
        onBoxDrawn
    ]);
    // ========== Gestion des événements touch ==========
    const handleTouchStart = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])((e)=>{
        if (e.touches.length !== 1) return;
        e.preventDefault();
        const touch = e.touches[0];
        const coords = getRelativeCoords(touch.clientX, touch.clientY);
        if (!coords) return;
        setIsDrawing(true);
        setStartPoint(coords);
        setCurrentBox(null);
        setDrawnBox(null);
    }, [
        getRelativeCoords
    ]);
    const handleTouchMove = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])((e)=>{
        if (!isDrawing || !startPoint || e.touches.length !== 1) return;
        e.preventDefault();
        const touch = e.touches[0];
        const coords = getRelativeCoords(touch.clientX, touch.clientY);
        if (!coords) return;
        const box = {
            x: Math.min(startPoint.x, coords.x),
            y: Math.min(startPoint.y, coords.y),
            width: Math.abs(coords.x - startPoint.x),
            height: Math.abs(coords.y - startPoint.y)
        };
        setCurrentBox(box);
    }, [
        isDrawing,
        startPoint,
        getRelativeCoords
    ]);
    const handleTouchEnd = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])(()=>{
        if (!isDrawing || !currentBox || !imageDimensions) {
            setIsDrawing(false);
            return;
        }
        if (currentBox.width > 10 && currentBox.height > 10) {
            setDrawnBox(currentBox);
            onBoxDrawn(currentBox, imageDimensions);
        }
        setIsDrawing(false);
        setStartPoint(null);
        setCurrentBox(null);
    }, [
        isDrawing,
        currentBox,
        imageDimensions,
        onBoxDrawn
    ]);
    /**
   * Réinitialise la boîte dessinée
   */ const handleClearBox = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])(()=>{
        setDrawnBox(null);
        setCurrentBox(null);
    }, []);
    // La boîte à afficher (en cours de dessin ou finalisée)
    const displayBox = currentBox || drawnBox;
    const boxColor = predictedCategory?.color || '#6B7280';
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
        className: "relative w-full",
        ref: containerRef,
        children: [
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                className: "relative w-full cursor-crosshair select-none touch-none",
                onMouseDown: handleMouseDown,
                onMouseMove: handleMouseMove,
                onMouseUp: handleMouseUp,
                onMouseLeave: handleMouseUp,
                onTouchStart: handleTouchStart,
                onTouchMove: handleTouchMove,
                onTouchEnd: handleTouchEnd,
                children: [
                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("img", {
                        ref: imageRef,
                        src: imageUrl,
                        alt: "Image à annoter",
                        className: "w-full h-auto max-h-[60vh] object-contain rounded-lg",
                        onLoad: handleImageLoad,
                        draggable: false
                    }, void 0, false, {
                        fileName: "[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx",
                        lineNumber: 212,
                        columnNumber: 9
                    }, this),
                    displayBox && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["Fragment"], {
                        children: [
                            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                className: "absolute pointer-events-none",
                                style: {
                                    left: `${displayBox.x}px`,
                                    top: `${displayBox.y}px`,
                                    width: `${displayBox.width}px`,
                                    height: `${displayBox.height}px`,
                                    border: `3px solid ${boxColor}`,
                                    backgroundColor: `${boxColor}20`,
                                    borderRadius: '4px'
                                }
                            }, void 0, false, {
                                fileName: "[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx",
                                lineNumber: 225,
                                columnNumber: 13
                            }, this),
                            predictedCategory && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                className: "absolute pointer-events-none px-2 py-1 text-xs font-semibold text-white rounded-t",
                                style: {
                                    left: `${displayBox.x}px`,
                                    top: `${displayBox.y - 24}px`,
                                    backgroundColor: boxColor,
                                    maxWidth: `${displayBox.width}px`,
                                    overflow: 'hidden',
                                    textOverflow: 'ellipsis',
                                    whiteSpace: 'nowrap'
                                },
                                children: predictedCategory.label
                            }, void 0, false, {
                                fileName: "[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx",
                                lineNumber: 240,
                                columnNumber: 15
                            }, this)
                        ]
                    }, void 0, true)
                ]
            }, void 0, true, {
                fileName: "[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx",
                lineNumber: 201,
                columnNumber: 7
            }, this),
            drawnBox && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("button", {
                onClick: handleClearBox,
                className: "absolute top-2 right-2 bg-red-500 hover:bg-red-600 text-white px-3 py-1 rounded-lg text-sm font-medium shadow-lg transition-colors",
                children: "Effacer la zone"
            }, void 0, false, {
                fileName: "[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx",
                lineNumber: 261,
                columnNumber: 9
            }, this),
            !drawnBox && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                className: "absolute bottom-2 left-2 right-2 text-center text-sm text-gray-500 bg-white/80 backdrop-blur-sm py-2 px-4 rounded-lg",
                children: "Cliquez et faites glisser pour encadrer le défaut"
            }, void 0, false, {
                fileName: "[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx",
                lineNumber: 271,
                columnNumber: 9
            }, this)
        ]
    }, void 0, true, {
        fileName: "[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx",
        lineNumber: 199,
        columnNumber: 5
    }, this);
}
}),
"[project]/industrial-claims-platform/apps/web/src/hooks/useDebounce.ts [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

/**
 * useDebounce Hook
 * Debounces a value change by a specified delay.
 * Useful for reducing API calls on rapid input changes.
 */ __turbopack_context__.s([
    "default",
    ()=>__TURBOPACK__default__export__,
    "useDebounce",
    ()=>useDebounce
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/next/dist/server/route-modules/app-page/vendored/ssr/react.js [app-ssr] (ecmascript)");
;
function useDebounce(value, delay = 500) {
    const [debouncedValue, setDebouncedValue] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(value);
    (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useEffect"])(()=>{
        // Set up the timeout
        const handler = setTimeout(()=>{
            setDebouncedValue(value);
        }, delay);
        // Clean up on value change or unmount
        return ()=>{
            clearTimeout(handler);
        };
    }, [
        value,
        delay
    ]);
    return debouncedValue;
}
const __TURBOPACK__default__export__ = useDebounce;
}),
"[externals]/util [external] (util, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("util", () => require("util"));

module.exports = mod;
}),
"[externals]/stream [external] (stream, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("stream", () => require("stream"));

module.exports = mod;
}),
"[externals]/path [external] (path, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("path", () => require("path"));

module.exports = mod;
}),
"[externals]/http [external] (http, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("http", () => require("http"));

module.exports = mod;
}),
"[externals]/https [external] (https, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("https", () => require("https"));

module.exports = mod;
}),
"[externals]/url [external] (url, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("url", () => require("url"));

module.exports = mod;
}),
"[externals]/fs [external] (fs, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("fs", () => require("fs"));

module.exports = mod;
}),
"[externals]/crypto [external] (crypto, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("crypto", () => require("crypto"));

module.exports = mod;
}),
"[externals]/http2 [external] (http2, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("http2", () => require("http2"));

module.exports = mod;
}),
"[externals]/assert [external] (assert, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("assert", () => require("assert"));

module.exports = mod;
}),
"[externals]/tty [external] (tty, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("tty", () => require("tty"));

module.exports = mod;
}),
"[externals]/os [external] (os, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("os", () => require("os"));

module.exports = mod;
}),
"[externals]/zlib [external] (zlib, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("zlib", () => require("zlib"));

module.exports = mod;
}),
"[externals]/events [external] (events, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("events", () => require("events"));

module.exports = mod;
}),
"[project]/industrial-claims-platform/apps/web/src/lib/api-client.ts [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

/**
 * API Client for Industrial Claims Intelligence Platform
 * Configured Axios instance with interceptors for error handling.
 */ __turbopack_context__.s([
    "default",
    ()=>__TURBOPACK__default__export__,
    "getClasses",
    ()=>getClasses,
    "healthCheck",
    ()=>healthCheck,
    "predictCategory",
    ()=>predictCategory,
    "submitClaim",
    ()=>submitClaim
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$axios$2f$lib$2f$axios$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/axios/lib/axios.js [app-ssr] (ecmascript)");
;
// API Configuration
const API_BASE_URL = ("TURBOPACK compile-time value", "http://localhost:8000") || 'http://localhost:8000';
// Create Axios instance
const apiClient = __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$axios$2f$lib$2f$axios$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["default"].create({
    baseURL: API_BASE_URL,
    timeout: 30000,
    headers: {
        'Content-Type': 'application/json'
    }
});
// Request interceptor
apiClient.interceptors.request.use((config)=>{
    // Add timestamp for debugging
    console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
    return config;
}, (error)=>{
    console.error('[API] Request error:', error);
    return Promise.reject(error);
});
// Response interceptor
apiClient.interceptors.response.use((response)=>{
    console.log(`[API] Response ${response.status}:`, response.data);
    return response;
}, (error)=>{
    const errorMessage = error.response?.data?.detail || error.message || 'Unknown error';
    console.error(`[API] Error ${error.response?.status}:`, errorMessage);
    // Re-throw with structured error
    const apiError = {
        detail: errorMessage,
        status: error.response?.status
    };
    return Promise.reject(apiError);
});
async function predictCategory(text, title) {
    const response = await apiClient.post('/predict', {
        text,
        title
    });
    return response.data;
}
async function submitClaim(image, yoloAnnotation, metadata) {
    const formData = new FormData();
    formData.append('image', image);
    // Combine annotation and metadata into json_data
    const jsonData = {
        yolo_annotation: yoloAnnotation,
        ...metadata
    };
    formData.append('json_data', JSON.stringify(jsonData));
    const response = await apiClient.post('/submit', formData, {
        headers: {
            'Content-Type': 'multipart/form-data'
        }
    });
    return response.data;
}
async function getClasses() {
    const response = await apiClient.get('/predict/classes');
    return response.data;
}
async function healthCheck() {
    const response = await apiClient.get('/health');
    return response.data;
}
const __TURBOPACK__default__export__ = apiClient;
}),
"[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "default",
    ()=>ClaimForm
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/next/dist/server/route-modules/app-page/vendored/ssr/react-jsx-dev-runtime.js [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/next/dist/server/route-modules/app-page/vendored/ssr/react.js [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$client$2f$app$2d$dir$2f$link$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/next/dist/client/app-dir/link.js [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$upload$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Upload$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/upload.js [app-ssr] (ecmascript) <export default as Upload>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$mic$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Mic$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/mic.js [app-ssr] (ecmascript) <export default as Mic>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$circle$2d$check$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__CheckCircle2$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/circle-check.js [app-ssr] (ecmascript) <export default as CheckCircle2>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$file$2d$image$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__FileImage$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/file-image.js [app-ssr] (ecmascript) <export default as FileImage>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$send$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Send$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/send.js [app-ssr] (ecmascript) <export default as Send>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$x$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__X$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/x.js [app-ssr] (ecmascript) <export default as X>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$database$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Database$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/database.js [app-ssr] (ecmascript) <export default as Database>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$loader$2d$circle$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Loader2$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/loader-circle.js [app-ssr] (ecmascript) <export default as Loader2>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$sparkles$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Sparkles$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/sparkles.js [app-ssr] (ecmascript) <export default as Sparkles>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$circle$2d$alert$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__AlertCircle$3e$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/node_modules/lucide-react/dist/esm/icons/circle-alert.js [app-ssr] (ecmascript) <export default as AlertCircle>");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$utils$2f$yoloConverter$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/src/utils/yoloConverter.ts [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$components$2f$BoundingBoxCanvas$2e$tsx__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/src/components/BoundingBoxCanvas.tsx [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$hooks$2f$useDebounce$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/src/hooks/useDebounce.ts [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$lib$2f$api$2d$client$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/industrial-claims-platform/apps/web/src/lib/api-client.ts [app-ssr] (ecmascript)");
'use client';
;
;
;
;
;
;
;
;
// Category color mapping for the AI prediction badge
const CATEGORY_COLORS = {
    'Maintenance': 'bg-orange-100 text-orange-800 border-orange-300',
    'Qualité': 'bg-purple-100 text-purple-800 border-purple-300',
    'IT': 'bg-blue-100 text-blue-800 border-blue-300',
    'Logistique': 'bg-green-100 text-green-800 border-green-300',
    'SAV': 'bg-yellow-100 text-yellow-800 border-yellow-300',
    'HSE': 'bg-red-100 text-red-800 border-red-300',
    'Classification': 'bg-gray-100 text-gray-800 border-gray-300'
};
function ClaimForm() {
    const [description, setDescription] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])('');
    const [imageFile, setImageFile] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [imageUrl, setImageUrl] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [imageDimensions, setImageDimensions] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [drawnBox, setDrawnBox] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [boxDimensions, setBoxDimensions] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [isSubmitting, setIsSubmitting] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(false);
    const [submitSuccess, setSubmitSuccess] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(false);
    // API-based prediction state
    const [apiPrediction, setApiPrediction] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    const [predictionState, setPredictionState] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])('idle');
    const [predictionError, setPredictionError] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])(null);
    // Debounce the description for API calls (500ms delay)
    const debouncedDescription = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$hooks$2f$useDebounce$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useDebounce"])(description, 500);
    // Local NLP simulation as fallback
    const localPrediction = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useMemo"])(()=>{
        return (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$utils$2f$yoloConverter$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["simulateNLPClassification"])(description);
    }, [
        description
    ]);
    // Effect: Call API for real-time classification when description changes
    (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useEffect"])(()=>{
        const fetchPrediction = async ()=>{
            // Only call API if description is long enough
            if (debouncedDescription.trim().length < 10) {
                setApiPrediction(null);
                setPredictionState('idle');
                return;
            }
            setPredictionState('loading');
            setPredictionError(null);
            try {
                const result = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$lib$2f$api$2d$client$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["predictCategory"])(debouncedDescription);
                setApiPrediction(result);
                setPredictionState('success');
            } catch (error) {
                console.error('Prediction API error:', error);
                setPredictionError('Classification API unavailable');
                setPredictionState('error');
            // Keep using local prediction as fallback
            }
        };
        fetchPrediction();
    }, [
        debouncedDescription
    ]);
    // Use API prediction class_id if available, otherwise use local simulation
    const effectiveClassId = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useMemo"])(()=>{
        if (apiPrediction) {
            return apiPrediction.class_id;
        }
        return localPrediction.category?.id ?? 99;
    }, [
        apiPrediction,
        localPrediction
    ]);
    const yoloAnnotation = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useMemo"])(()=>{
        if (!drawnBox || !boxDimensions) return null;
        const naturalCoords = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$utils$2f$yoloConverter$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["displayToNaturalCoords"])(drawnBox, boxDimensions);
        return (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$utils$2f$yoloConverter$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["convertToYoloFormat"])(naturalCoords, boxDimensions, effectiveClassId);
    }, [
        drawnBox,
        boxDimensions,
        effectiveClassId
    ]);
    const yoloString = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useMemo"])(()=>{
        return yoloAnnotation ? (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$utils$2f$yoloConverter$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["generateYoloString"])(yoloAnnotation) : null;
    }, [
        yoloAnnotation
    ]);
    const handleImageUpload = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])((e)=>{
        const file = e.target.files?.[0];
        if (!file) return;
        if (!file.type.startsWith('image/')) {
            alert('Veuillez sélectionner une image valide');
            return;
        }
        setImageFile(file);
        setDrawnBox(null);
        setBoxDimensions(null);
        const url = URL.createObjectURL(file);
        setImageUrl(url);
    }, []);
    (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useEffect"])(()=>{
        return ()=>{
            if (imageUrl) {
                URL.revokeObjectURL(imageUrl);
            }
        };
    }, [
        imageUrl
    ]);
    const handleImageLoaded = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])((dimensions)=>{
        setImageDimensions(dimensions);
    }, []);
    const handleBoxDrawn = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])((box, dimensions)=>{
        setDrawnBox(box);
        setBoxDimensions(dimensions);
    }, []);
    const handleRemoveImage = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])(()=>{
        if (imageUrl) {
            URL.revokeObjectURL(imageUrl);
        }
        setImageFile(null);
        setImageUrl(null);
        setDrawnBox(null);
        setBoxDimensions(null);
        setImageDimensions(null);
    }, [
        imageUrl
    ]);
    const handleSubmit = (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useCallback"])(async ()=>{
        if (!description.trim() || !imageFile || !yoloAnnotation || !yoloString) {
            alert('Veuillez compléter tous les champs et encadrer le défaut sur l\'image');
            return;
        }
        setIsSubmitting(true);
        const submission = {
            metadata: {
                description: description.trim(),
                timestamp: new Date().toISOString()
            },
            image: imageFile,
            yolo_annotation: yoloAnnotation,
            yolo_string: yoloString
        };
        // Log de debug
        console.log('='.repeat(60));
        console.log('📦 SOUMISSION DE RÉCLAMATION');
        console.log('='.repeat(60));
        console.log(JSON.stringify({
            metadata: submission.metadata,
            image: {
                name: imageFile.name,
                size: imageFile.size
            },
            yolo_annotation: submission.yolo_annotation,
            yolo_string: submission.yolo_string,
            api_prediction: apiPrediction
        }, null, 2));
        console.log('='.repeat(60));
        try {
            // Call the FastAPI backend directly
            const result = await (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$lib$2f$api$2d$client$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["submitClaim"])(imageFile, yoloAnnotation, {
                description: submission.metadata.description,
                timestamp: submission.metadata.timestamp,
                predicted_category: apiPrediction?.category,
                predicted_confidence: apiPrediction?.confidence
            });
            console.log('✅ Sauvegardée:', result);
            setIsSubmitting(false);
            setSubmitSuccess(true);
            setTimeout(()=>{
                setSubmitSuccess(false);
                setDescription('');
                setApiPrediction(null);
                handleRemoveImage();
            }, 3000);
        } catch (error) {
            console.error('❌ Erreur:', error);
            alert('Erreur lors de la sauvegarde. Vérifiez la console.');
            setIsSubmitting(false);
        }
    }, [
        description,
        imageFile,
        yoloAnnotation,
        yoloString,
        apiPrediction,
        handleRemoveImage
    ]);
    const isFormValid = description.trim().length >= 10 && imageFile && drawnBox && (localPrediction.category || apiPrediction);
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
        className: "min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 py-8 px-4",
        children: /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
            className: "max-w-2xl mx-auto",
            children: [
                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                    className: "relative mb-8",
                    children: [
                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$client$2f$app$2d$dir$2f$link$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["default"], {
                            href: "/submissions",
                            className: "absolute top-0 right-0 bg-slate-700 hover:bg-slate-800 text-white px-3 py-2 rounded-lg font-medium transition-colors flex items-center gap-2",
                            children: [
                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$database$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Database$3e$__["Database"], {
                                    className: "w-4 h-4"
                                }, void 0, false, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 240,
                                    columnNumber: 13
                                }, this),
                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                    className: "hidden sm:inline text-sm",
                                    children: "Données"
                                }, void 0, false, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 241,
                                    columnNumber: 13
                                }, this)
                            ]
                        }, void 0, true, {
                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                            lineNumber: 236,
                            columnNumber: 11
                        }, this),
                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                            className: "text-center",
                            children: [
                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("h1", {
                                    className: "text-3xl font-bold text-gray-900 mb-2",
                                    children: "Déclarer un sinistre"
                                }, void 0, false, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 245,
                                    columnNumber: 13
                                }, this),
                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                                    className: "text-gray-600",
                                    children: "Décrivez le problème et identifiez la zone endommagée sur votre photo"
                                }, void 0, false, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 248,
                                    columnNumber: 13
                                }, this)
                            ]
                        }, void 0, true, {
                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                            lineNumber: 244,
                            columnNumber: 11
                        }, this)
                    ]
                }, void 0, true, {
                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                    lineNumber: 235,
                    columnNumber: 9
                }, this),
                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                    className: "bg-white rounded-2xl shadow-xl p-6 space-y-6",
                    children: [
                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                            className: "space-y-3",
                            children: [
                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("label", {
                                    className: "block text-sm font-semibold text-gray-700",
                                    children: "1. Décrivez le problème"
                                }, void 0, false, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 258,
                                    columnNumber: 13
                                }, this),
                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                    className: "relative",
                                    children: [
                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("textarea", {
                                            value: description,
                                            onChange: (e)=>setDescription(e.target.value),
                                            placeholder: "Ex: Mon pare-brise a été fissuré par un caillou...",
                                            className: "w-full h-32 px-4 py-3 border border-gray-200 rounded-xl resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all text-gray-800 placeholder:text-gray-400"
                                        }, void 0, false, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 263,
                                            columnNumber: 15
                                        }, this),
                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("button", {
                                            type: "button",
                                            className: "absolute bottom-3 right-3 p-2 text-gray-400 hover:text-blue-500 hover:bg-blue-50 rounded-lg transition-colors",
                                            title: "Dictée vocale (bientôt)",
                                            children: /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$mic$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Mic$3e$__["Mic"], {
                                                className: "w-5 h-5"
                                            }, void 0, false, {
                                                fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                lineNumber: 275,
                                                columnNumber: 17
                                            }, this)
                                        }, void 0, false, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 270,
                                            columnNumber: 15
                                        }, this)
                                    ]
                                }, void 0, true, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 262,
                                    columnNumber: 13
                                }, this),
                                description.trim().length >= 10 && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                    className: "flex items-center gap-2 flex-wrap",
                                    children: [
                                        predictionState === 'loading' && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                            className: "flex items-center gap-2 text-sm text-gray-500",
                                            children: [
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$loader$2d$circle$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Loader2$3e$__["Loader2"], {
                                                    className: "w-4 h-4 animate-spin"
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 284,
                                                    columnNumber: 21
                                                }, this),
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                                    children: "Analyse en cours..."
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 285,
                                                    columnNumber: 21
                                                }, this)
                                            ]
                                        }, void 0, true, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 283,
                                            columnNumber: 19
                                        }, this),
                                        predictionState === 'success' && apiPrediction && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                            className: "flex items-center gap-2",
                                            children: [
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$sparkles$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Sparkles$3e$__["Sparkles"], {
                                                    className: "w-4 h-4 text-blue-500"
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 291,
                                                    columnNumber: 21
                                                }, this),
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                                    className: `px-3 py-1 rounded-full text-sm font-medium border ${CATEGORY_COLORS[apiPrediction.category] || 'bg-gray-100 text-gray-800 border-gray-300'}`,
                                                    children: apiPrediction.category
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 292,
                                                    columnNumber: 21
                                                }, this),
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                                    className: "text-sm text-gray-500",
                                                    children: [
                                                        Math.round(apiPrediction.confidence * 100),
                                                        "% confiance"
                                                    ]
                                                }, void 0, true, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 295,
                                                    columnNumber: 21
                                                }, this)
                                            ]
                                        }, void 0, true, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 290,
                                            columnNumber: 19
                                        }, this),
                                        predictionState === 'error' && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                            className: "flex items-center gap-2 text-sm text-amber-600",
                                            children: [
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$circle$2d$alert$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__AlertCircle$3e$__["AlertCircle"], {
                                                    className: "w-4 h-4"
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 303,
                                                    columnNumber: 21
                                                }, this),
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                                    children: "API indisponible - classification locale active"
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 304,
                                                    columnNumber: 21
                                                }, this),
                                                localPrediction.category && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                                    className: "px-2 py-0.5 bg-gray-100 text-gray-700 rounded text-xs",
                                                    children: localPrediction.category.label
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 306,
                                                    columnNumber: 23
                                                }, this)
                                            ]
                                        }, void 0, true, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 302,
                                            columnNumber: 19
                                        }, this)
                                    ]
                                }, void 0, true, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 281,
                                    columnNumber: 15
                                }, this)
                            ]
                        }, void 0, true, {
                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                            lineNumber: 257,
                            columnNumber: 11
                        }, this),
                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                            className: "space-y-3",
                            children: [
                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("label", {
                                    className: "block text-sm font-semibold text-gray-700",
                                    children: "2. Ajoutez une photo du dommage"
                                }, void 0, false, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 318,
                                    columnNumber: 13
                                }, this),
                                !imageUrl ? /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("label", {
                                    className: "flex flex-col items-center justify-center w-full h-48 border-2 border-dashed border-gray-300 rounded-xl cursor-pointer hover:border-blue-400 hover:bg-blue-50/50 transition-all group",
                                    children: [
                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                            className: "flex flex-col items-center justify-center pt-5 pb-6",
                                            children: [
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$upload$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Upload$3e$__["Upload"], {
                                                    className: "w-10 h-10 text-gray-400 group-hover:text-blue-500 mb-3 transition-colors"
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 325,
                                                    columnNumber: 19
                                                }, this),
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                                                    className: "mb-2 text-sm text-gray-500",
                                                    children: [
                                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                                            className: "font-semibold text-blue-600",
                                                            children: "Cliquez pour télécharger"
                                                        }, void 0, false, {
                                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                            lineNumber: 327,
                                                            columnNumber: 21
                                                        }, this),
                                                        ' ',
                                                        "ou glissez-déposez"
                                                    ]
                                                }, void 0, true, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 326,
                                                    columnNumber: 19
                                                }, this),
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                                                    className: "text-xs text-gray-400",
                                                    children: "PNG, JPG jusqu'à 10MB"
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 330,
                                                    columnNumber: 19
                                                }, this)
                                            ]
                                        }, void 0, true, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 324,
                                            columnNumber: 17
                                        }, this),
                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("input", {
                                            type: "file",
                                            className: "hidden",
                                            accept: "image/*",
                                            onChange: handleImageUpload
                                        }, void 0, false, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 332,
                                            columnNumber: 17
                                        }, this)
                                    ]
                                }, void 0, true, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 323,
                                    columnNumber: 15
                                }, this) : /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                    className: "space-y-3",
                                    children: [
                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                            className: "flex items-center justify-between bg-gray-50 rounded-lg px-4 py-2",
                                            children: [
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                                    className: "flex items-center gap-2 text-sm text-gray-600",
                                                    children: [
                                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$file$2d$image$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__FileImage$3e$__["FileImage"], {
                                                            className: "w-4 h-4"
                                                        }, void 0, false, {
                                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                            lineNumber: 343,
                                                            columnNumber: 21
                                                        }, this),
                                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                                            className: "truncate max-w-[200px]",
                                                            children: imageFile?.name
                                                        }, void 0, false, {
                                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                            lineNumber: 344,
                                                            columnNumber: 21
                                                        }, this)
                                                    ]
                                                }, void 0, true, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 342,
                                                    columnNumber: 19
                                                }, this),
                                                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("button", {
                                                    onClick: handleRemoveImage,
                                                    className: "p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded transition-colors",
                                                    children: /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$x$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__X$3e$__["X"], {
                                                        className: "w-5 h-5"
                                                    }, void 0, false, {
                                                        fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                        lineNumber: 350,
                                                        columnNumber: 21
                                                    }, this)
                                                }, void 0, false, {
                                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                                    lineNumber: 346,
                                                    columnNumber: 19
                                                }, this)
                                            ]
                                        }, void 0, true, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 341,
                                            columnNumber: 17
                                        }, this),
                                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$src$2f$components$2f$BoundingBoxCanvas$2e$tsx__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["default"], {
                                            imageUrl: imageUrl,
                                            predictedCategory: localPrediction.category,
                                            onBoxDrawn: handleBoxDrawn,
                                            onImageLoaded: handleImageLoaded
                                        }, void 0, false, {
                                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                            lineNumber: 354,
                                            columnNumber: 17
                                        }, this)
                                    ]
                                }, void 0, true, {
                                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                    lineNumber: 340,
                                    columnNumber: 15
                                }, this)
                            ]
                        }, void 0, true, {
                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                            lineNumber: 317,
                            columnNumber: 11
                        }, this),
                        /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("button", {
                            onClick: handleSubmit,
                            disabled: !isFormValid || isSubmitting,
                            className: `w-full py-4 px-6 rounded-xl font-semibold text-white transition-all flex items-center justify-center gap-2 ${isFormValid && !isSubmitting ? 'bg-blue-600 hover:bg-blue-700 shadow-lg shadow-blue-200 hover:shadow-xl hover:shadow-blue-300' : 'bg-gray-300 cursor-not-allowed'}`,
                            children: isSubmitting ? /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["Fragment"], {
                                children: [
                                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                                        className: "w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin"
                                    }, void 0, false, {
                                        fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                        lineNumber: 376,
                                        columnNumber: 17
                                    }, this),
                                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                        children: "Envoi en cours..."
                                    }, void 0, false, {
                                        fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                        lineNumber: 377,
                                        columnNumber: 17
                                    }, this)
                                ]
                            }, void 0, true) : submitSuccess ? /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["Fragment"], {
                                children: [
                                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$circle$2d$check$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__CheckCircle2$3e$__["CheckCircle2"], {
                                        className: "w-5 h-5"
                                    }, void 0, false, {
                                        fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                        lineNumber: 381,
                                        columnNumber: 17
                                    }, this),
                                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                        children: "Réclamation envoyée !"
                                    }, void 0, false, {
                                        fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                        lineNumber: 382,
                                        columnNumber: 17
                                    }, this)
                                ]
                            }, void 0, true) : /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["Fragment"], {
                                children: [
                                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$lucide$2d$react$2f$dist$2f$esm$2f$icons$2f$send$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__$3c$export__default__as__Send$3e$__["Send"], {
                                        className: "w-5 h-5"
                                    }, void 0, false, {
                                        fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                        lineNumber: 386,
                                        columnNumber: 17
                                    }, this),
                                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                        children: "Valider ma réclamation"
                                    }, void 0, false, {
                                        fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                                        lineNumber: 387,
                                        columnNumber: 17
                                    }, this)
                                ]
                            }, void 0, true)
                        }, void 0, false, {
                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                            lineNumber: 365,
                            columnNumber: 11
                        }, this),
                        !isFormValid && description.length > 0 && /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                            className: "text-center text-sm text-gray-500",
                            children: [
                                !imageFile && 'Ajoutez une photo pour continuer',
                                imageFile && !drawnBox && 'Encadrez le défaut sur l\'image',
                                description.trim().length < 10 && description.trim().length > 0 && 'Description trop courte (min. 10 caractères)'
                            ]
                        }, void 0, true, {
                            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                            lineNumber: 393,
                            columnNumber: 13
                        }, this)
                    ]
                }, void 0, true, {
                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                    lineNumber: 255,
                    columnNumber: 9
                }, this),
                /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$industrial$2d$claims$2d$platform$2f$apps$2f$web$2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                    className: "text-center text-xs text-gray-400 mt-6",
                    children: "Vos données sont traitées de manière sécurisée et confidentielle"
                }, void 0, false, {
                    fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
                    lineNumber: 401,
                    columnNumber: 9
                }, this)
            ]
        }, void 0, true, {
            fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
            lineNumber: 233,
            columnNumber: 7
        }, this)
    }, void 0, false, {
        fileName: "[project]/industrial-claims-platform/apps/web/src/components/ClaimForm.tsx",
        lineNumber: 232,
        columnNumber: 5
    }, this);
}
}),
];

//# sourceMappingURL=%5Broot-of-the-server%5D__196a157a._.js.map