package dev.turbodesktop.remote

import android.app.Activity
import android.provider.Settings
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.interaction.InteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.composed
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.view.WindowCompat

val BeVietnamPro = FontFamily(
    Font(R.font.be_vietnam_pro_regular, FontWeight.Normal),
    Font(R.font.be_vietnam_pro_medium, FontWeight.Medium),
    Font(R.font.be_vietnam_pro_semibold, FontWeight.SemiBold),
    Font(R.font.be_vietnam_pro_bold, FontWeight.Bold),
)

val JetBrainsMono = FontFamily(
    Font(R.font.jetbrains_mono, FontWeight.Normal),
    Font(R.font.jetbrains_mono, FontWeight.Medium),
    Font(R.font.jetbrains_mono, FontWeight.SemiBold),
    Font(R.font.jetbrains_mono, FontWeight.Bold),
)

@Immutable
data class TurboColors(
    val bg: Color = Color(0xFF09090B),
    val surfaceContainerLow: Color = Color(0xFF0E0E11),
    val surfaceContainer: Color = Color(0xFF121215),
    val surfaceContainerHigh: Color = Color(0xFF1A1A1F),
    val surfaceContainerHighest: Color = Color(0xFF232329),
    val onSurface: Color = Color(0xFFF4F4F5),
    val onSurfaceVariant: Color = Color(0xFFA1A1AA),
    val muted: Color = Color(0xFF8A8A95),
    val outline: Color = Color(0xFF3A3A44),
    val outlineVariant: Color = Color(0xFF26262C),
    val topHighlight: Color = Color(0x14FFFFFF),
    val primary: Color = Color(0xFFE0461D),
    val onPrimary: Color = Color(0xFFFAFAFA),
    val primaryContainer: Color = Color(0xFF2B130B),
    val onPrimaryContainer: Color = Color(0xFFFF8E6B),
    val healthy: Color = Color(0xFF10B981),
    val onHealthy: Color = Color(0xFF042218),
    val healthyContainer: Color = Color(0xFF0B241C),
    val onHealthyContainer: Color = Color(0xFF6EE7B7),
    val ai: Color = Color(0xFFE0461D),
    val aiText: Color = Color(0xFFFF7A52),
    val onAi: Color = Color(0xFFFAFAFA),
    val aiContainer: Color = Color(0xFF2B130B),
    val onAiContainer: Color = Color(0xFFFFA588),
    val stop: Color = Color(0xFFEF4444),
    val onStop: Color = Color(0xFFFFFFFF),
    val stopText: Color = Color(0xFFF87171),
    val stopContainer: Color = Color(0xFF2A1113),
    val onStopContainer: Color = Color(0xFFFCA5A5),
    val warn: Color = Color(0xFFF59E0B),
    val onWarn: Color = Color(0xFF1A1000),
    val warnContainer: Color = Color(0xFF2B1F08),
    val onWarnContainer: Color = Color(0xFFFCD34D),
    val inverse: Color = Color(0xFFF4F4F5),
    val onInverse: Color = Color(0xFF09090B),
    val scrim: Color = Color(0xA6000000),
    val viewfinderBg: Color = Color(0xFF050507),
    val cropBg: Color = Color(0xFF0B0B0E),
    val chartBar: Color = Color(0xFF3F3F46),
    val playerPillBg: Color = Color(0xCC09090B),
    val playerScrimTop: Color = Color(0xB309090B),
    val playerScrimBottom: Color = Color(0xCC09090B),
)

val DefaultTurboColors = TurboColors()
val LocalTurboColors = staticCompositionLocalOf { DefaultTurboColors }

private val TurboColorScheme = darkColorScheme(
    primary = DefaultTurboColors.primary,
    onPrimary = DefaultTurboColors.onPrimary,
    primaryContainer = DefaultTurboColors.primaryContainer,
    onPrimaryContainer = DefaultTurboColors.onPrimaryContainer,
    secondary = DefaultTurboColors.healthy,
    onSecondary = DefaultTurboColors.onHealthy,
    secondaryContainer = DefaultTurboColors.healthyContainer,
    onSecondaryContainer = DefaultTurboColors.onHealthyContainer,
    tertiary = DefaultTurboColors.warn,
    onTertiary = DefaultTurboColors.onWarn,
    tertiaryContainer = DefaultTurboColors.warnContainer,
    onTertiaryContainer = DefaultTurboColors.onWarnContainer,
    error = DefaultTurboColors.stop,
    onError = DefaultTurboColors.onStop,
    errorContainer = DefaultTurboColors.stopContainer,
    onErrorContainer = DefaultTurboColors.onStopContainer,
    background = DefaultTurboColors.bg,
    onBackground = DefaultTurboColors.onSurface,
    surface = DefaultTurboColors.bg,
    onSurface = DefaultTurboColors.onSurface,
    onSurfaceVariant = DefaultTurboColors.onSurfaceVariant,
    surfaceContainerLowest = DefaultTurboColors.bg,
    surfaceContainerLow = DefaultTurboColors.surfaceContainerLow,
    surfaceContainer = DefaultTurboColors.surfaceContainer,
    surfaceContainerHigh = DefaultTurboColors.surfaceContainerHigh,
    surfaceContainerHighest = DefaultTurboColors.surfaceContainerHighest,
    outline = DefaultTurboColors.outline,
    outlineVariant = DefaultTurboColors.outlineVariant,
    inverseSurface = DefaultTurboColors.inverse,
    inverseOnSurface = DefaultTurboColors.onInverse,
    scrim = Color.Black,
)

private const val TNUM = "tnum"
private const val TNUM_NO_LIGA = "tnum, liga 0, calt 0"

val TurboTypography = Typography(
    headlineMedium = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.Bold,
        fontSize = 26.sp,
        lineHeight = 32.sp,
        letterSpacing = (-0.78).sp,
        fontFeatureSettings = TNUM,
    ),
    headlineSmall = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.Bold,
        fontSize = 22.sp,
        lineHeight = 28.sp,
        letterSpacing = (-0.55).sp,
        fontFeatureSettings = TNUM,
    ),
    titleLarge = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.SemiBold,
        fontSize = 19.sp,
        lineHeight = 26.sp,
        letterSpacing = (-0.38).sp,
        fontFeatureSettings = TNUM,
    ),
    titleMedium = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.SemiBold,
        fontSize = 16.sp,
        lineHeight = 22.sp,
        letterSpacing = (-0.24).sp,
        fontFeatureSettings = TNUM,
    ),
    bodyLarge = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.Normal,
        fontSize = 15.sp,
        lineHeight = 22.sp,
        fontFeatureSettings = TNUM,
    ),
    bodyMedium = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.Normal,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        fontFeatureSettings = TNUM,
    ),
    bodySmall = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.Normal,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        fontFeatureSettings = TNUM,
    ),
    labelLarge = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.Medium,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        fontFeatureSettings = TNUM,
    ),
    labelMedium = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.Medium,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        fontFeatureSettings = TNUM,
    ),
)

object TurboType {
    val button = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.SemiBold,
        fontSize = 15.sp,
        lineHeight = 22.sp,
        letterSpacing = (-0.15).sp,
        fontFeatureSettings = TNUM,
    )
    val buttonSmall = TextStyle(
        fontFamily = BeVietnamPro,
        fontWeight = FontWeight.SemiBold,
        fontSize = 13.sp,
        lineHeight = 18.sp,
        fontFeatureSettings = TNUM,
    )
    val monoMicro = TextStyle(
        fontFamily = JetBrainsMono,
        fontWeight = FontWeight.SemiBold,
        fontSize = 11.sp,
        lineHeight = 14.sp,
        letterSpacing = 1.1.sp,
        fontFeatureSettings = TNUM_NO_LIGA,
    )
    val monoTelemetry = TextStyle(
        fontFamily = JetBrainsMono,
        fontWeight = FontWeight.Medium,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        letterSpacing = 0.2.sp,
        fontFeatureSettings = TNUM_NO_LIGA,
    )
    val monoKey = TextStyle(
        fontFamily = JetBrainsMono,
        fontWeight = FontWeight.Medium,
        fontSize = 20.sp,
        lineHeight = 28.sp,
        letterSpacing = 1.sp,
        fontFeatureSettings = TNUM_NO_LIGA,
    )
    val monoOtp = TextStyle(
        fontFamily = JetBrainsMono,
        fontWeight = FontWeight.SemiBold,
        fontSize = 24.sp,
        lineHeight = 30.sp,
        fontFeatureSettings = TNUM_NO_LIGA,
    )
    val monoCode = TextStyle(
        fontFamily = JetBrainsMono,
        fontWeight = FontWeight.Medium,
        fontSize = 13.sp,
        lineHeight = 20.sp,
        fontFeatureSettings = TNUM_NO_LIGA,
    )
    val monoTime = TextStyle(
        fontFamily = JetBrainsMono,
        fontWeight = FontWeight.Normal,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        fontFeatureSettings = TNUM_NO_LIGA,
    )
}

object TurboRadii {
    val extraSmall = RoundedCornerShape(4.dp)
    val small = RoundedCornerShape(6.dp)
    val medium = RoundedCornerShape(8.dp)
    val large = RoundedCornerShape(10.dp)
    val largeIncreased = RoundedCornerShape(10.dp)
    val extraLargeTop = RoundedCornerShape(topStart = 14.dp, topEnd = 14.dp)
    val full = CircleShape
}

val TurboShapes = Shapes(
    extraSmall = TurboRadii.extraSmall,
    small = TurboRadii.small,
    medium = TurboRadii.medium,
    large = TurboRadii.large,
    extraLarge = RoundedCornerShape(14.dp),
)

object TurboSpacing {
    val gutter = 16.dp
    val cardPadding = 16.dp
    val groupGap = 8.dp
    val itemGap = 12.dp
    val sectionGap = 24.dp
    val rowOneLine = 56.dp
    val rowTwoLine = 64.dp
    val dividerInset = 56.dp
    val touchMin = 48.dp
    val buttonPrimary = 52.dp
    val buttonSecondary = 48.dp
}

object TurboMotion {
    const val SHORT_MS = 100
    const val PRESS_MS = 140
    const val MEDIUM_MS = 250
    const val EXIT_MS = 200
    const val LONG_MS = 400
    const val EDGE_HALF_CYCLE_MS = 800 // 1600 ms full cycle
    val EASE_OUT_QUINT = CubicBezierEasing(0.22f, 1f, 0.36f, 1f)
}

@Composable
fun rememberReducedMotion(): Boolean {
    val ctx = LocalContext.current
    return remember(ctx) {
        try {
            Settings.Global.getFloat(ctx.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f
        } catch (_: Exception) {
            false
        }
    }
}

/** Tactile hardware press feedback: crisp 0.97f scale on press with ease-out-quint, honoring reduced motion. */
fun Modifier.tactilePress(
    interactionSource: InteractionSource,
    enabled: Boolean = true,
    pressedScale: Float = 0.97f,
): Modifier = composed {
    val pressed by interactionSource.collectIsPressedAsState()
    val reducedMotion = rememberReducedMotion()
    val scale by animateFloatAsState(
        targetValue = if (pressed && enabled && !reducedMotion) pressedScale else 1f,
        animationSpec = tween(durationMillis = TurboMotion.PRESS_MS, easing = TurboMotion.EASE_OUT_QUINT),
        label = "tactilePress",
    )
    graphicsLayer {
        scaleX = scale
        scaleY = scale
    }
}

/** Industrial obsidian panel surface with crisp 1dp hairline border and subtle top highlight edge. */
fun Modifier.industrialCard(
    shape: Shape = TurboRadii.large,
    bg: Color? = null,
    borderColor: Color? = null,
    borderWidth: Dp = 1.dp,
    topHighlight: Boolean = true,
): Modifier = composed {
    val c = LocalTurboColors.current
    val fill = bg ?: c.surfaceContainer
    val stroke = borderColor ?: c.outlineVariant
    val highlight = c.topHighlight
    this
        .clip(shape)
        .background(fill)
        .then(
            if (topHighlight) {
                Modifier.drawWithContent {
                    drawContent()
                    drawLine(
                        color = highlight,
                        start = Offset(1.dp.toPx(), 0.5.dp.toPx()),
                        end = Offset(size.width - 1.dp.toPx(), 0.5.dp.toPx()),
                        strokeWidth = 1.dp.toPx(),
                    )
                }
            } else {
                Modifier
            }
        )
        .border(borderWidth, stroke, shape)
}

@Composable
fun TurboTheme(content: @Composable () -> Unit) {
    val view = LocalView.current
    if (!view.isInEditMode) {
        SideEffect {
            val window = (view.context as? Activity)?.window ?: return@SideEffect
            WindowCompat.getInsetsController(window, view).apply {
                isAppearanceLightStatusBars = false
                isAppearanceLightNavigationBars = false
            }
        }
    }
    CompositionLocalProvider(LocalTurboColors provides DefaultTurboColors) {
        MaterialTheme(
            colorScheme = TurboColorScheme,
            typography = TurboTypography,
            shapes = TurboShapes,
        ) {
            Box(Modifier.fillMaxSize().background(DefaultTurboColors.bg)) {
                content()
            }
        }
    }
}
