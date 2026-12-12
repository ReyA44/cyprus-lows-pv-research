"""Cartographic and seasonal time-series plotting helpers."""

from __future__ import annotations

import numpy as np
from scipy.stats import pearsonr, spearmanr


def plot_map(
    extent=(0, 50, 25, 60),
    field=None,
    lons=None,
    lats=None,
    field_kwargs=None,
    z_field=None,
    z_lons=None,
    z_lats=None,
    z_levels: int = 20,
    markers=None,
    rect=None,
    title: str = "",
    figsize=(12, 8),
    ax=None,
    show: bool = True,
):
    """Plot a 2D atmospheric field, Z contours, markers, and search box over the study domain."""
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    import matplotlib.pyplot as plt
    import xarray as xr

    created_fig = ax is None
    if created_fig:
        fig, ax = plt.subplots(subplot_kw={"projection": ccrs.PlateCarree()}, figsize=figsize)

    ax.set_extent(extent, crs=ccrs.PlateCarree())
    ax.add_feature(cfeature.COASTLINE, linewidth=0.8)
    ax.add_feature(cfeature.BORDERS, linestyle=":", linewidth=0.5, alpha=0.5)
    gl = ax.gridlines(draw_labels=True, linewidth=0.5, color="gray", alpha=0.5, linestyle="--")
    gl.top_labels = False
    gl.right_labels = False

    f_lons, f_lats = lons, lats
    if field is not None:
        fk = dict(cmap="hot_r", vmin=-1, vmax=10, colorbar_label="PV [PVU]")
        if field_kwargs:
            fk.update(field_kwargs)
        if isinstance(field, xr.DataArray):
            f_lons = field.longitude.values if "longitude" in field.dims else lons
            f_lats = field.latitude.values if "latitude" in field.dims else lats
            f_data = field.values
        else:
            f_data = field
        pcm = ax.pcolormesh(
            f_lons,
            f_lats,
            f_data,
            cmap=fk["cmap"],
            vmin=fk["vmin"],
            vmax=fk["vmax"],
            shading="auto",
            transform=ccrs.PlateCarree(),
        )
        plt.colorbar(pcm, ax=ax, orientation="horizontal", pad=0.05, label=fk["colorbar_label"])

    if z_field is not None:
        zx = z_lons if z_lons is not None else f_lons
        zy = z_lats if z_lats is not None else f_lats
        if zx is not None and zy is not None:
            contours = ax.contour(
                zx, zy, z_field, levels=z_levels, colors="gray", linewidths=0.8, transform=ccrs.PlateCarree()
            )
            ax.clabel(contours, inline=True, fontsize=8)

    if markers:
        for m in markers:
            ax.plot(
                m["lon"],
                m["lat"],
                "o",
                color=m.get("color", "blue"),
                markersize=m.get("size", 10),
                markeredgecolor=m.get("edgecolor", "black"),
                transform=ccrs.PlateCarree(),
                label=m.get("label"),
            )
        if any(m.get("label") for m in markers):
            ax.legend(loc="upper left", fontsize=9)

    if rect:
        rect_lons = [rect["lon_min"], rect["lon_max"], rect["lon_max"], rect["lon_min"], rect["lon_min"]]
        rect_lats = [rect["lat_min"], rect["lat_min"], rect["lat_max"], rect["lat_max"], rect["lat_min"]]
        ax.plot(
            rect_lons,
            rect_lats,
            color=rect.get("color", "red"),
            linestyle=rect.get("linestyle", "-"),
            linewidth=2,
            transform=ccrs.PlateCarree(),
        )

    if title:
        ax.set_title(title, fontweight="bold")
    if created_fig and show:
        plt.tight_layout()
        plt.show()
    return (fig, ax) if created_fig else ax


def plot_corr_timeseries(df, feature: str, title: str = "", show: bool = True):
    """Plot a seasonal feature (auto-scaled) alongside rainfall ratio R = M/C with correlation stats."""
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(14, 5))
    r_vals = df["R"].to_numpy(dtype=float)
    x_vals = df[feature].to_numpy(dtype=float)

    x_std, r_std = np.nanstd(x_vals), np.nanstd(r_vals)
    scale = r_std / x_std if x_std > 0 else 1.0
    shift = np.nanmean(r_vals) - np.nanmean(x_vals) * scale
    x_scaled = x_vals * scale + shift

    idx = df.index
    ax.plot(idx, x_scaled, label=f"{feature} (scaled)", linewidth=2)
    ax.plot(idx, r_vals, label="R = M/C", linewidth=2, alpha=0.85)

    valid = np.isfinite(x_vals) & np.isfinite(r_vals)
    if valid.sum() >= 3:
        pr, pp = pearsonr(x_vals[valid], r_vals[valid])
        sr, sp = spearmanr(x_vals[valid], r_vals[valid])
    else:
        pr = pp = sr = sp = float("nan")

    ax.set_title(
        f"{title}\nPearson r={pr:.3f} (p={pp:.4f})   Spearman rho={sr:.3f} (p={sp:.4f})",
        fontweight="bold",
    )
    ax.set_xlabel("Season", fontweight="bold")
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    if show:
        plt.show()
    return fig, ax
