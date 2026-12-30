// BetterGovPH Open Data Visualization - Standalone Application

use actix_files as fs;
use actix_cors::Cors;
use actix_web::{guard, web, App, Error as ActixError, HttpRequest, HttpResponse, HttpServer};
use tera::{Tera, Context};

mod utils;
mod project_documents;
use utils::*;
use serde::Deserialize;
use std::path::{Component, Path};

/// Reject a static request if any component beneath its mount is a symlink.
/// This keeps the ODV checkout from serving files stored in the sibling `nep`
/// repository through compatibility symlinks.
fn static_path_has_no_symlinks(root: &Path, relative_path: &Path) -> bool {
    let mut candidate = root.to_path_buf();

    for component in relative_path.components() {
        match component {
            Component::Normal(segment) => candidate.push(segment),
            _ => return false,
        }

        let Ok(metadata) = std::fs::symlink_metadata(&candidate) else {
            return false;
        };
        if metadata.file_type().is_symlink() {
            return false;
        }
    }

    true
}

fn open_non_symlink_file(path: impl AsRef<Path>) -> std::io::Result<fs::NamedFile> {
    let path = path.as_ref();
    if !static_path_has_no_symlinks(Path::new("."), path) {
        return Err(std::io::Error::new(
            std::io::ErrorKind::PermissionDenied,
            "symlink paths are not served",
        ));
    }

    fs::NamedFile::open(path)
}

// Route handlers

// BetterGovPH Homepage
async fn favicon() -> Result<fs::NamedFile, ActixError> {
    open_non_symlink_file("static/favicon.ico").map_err(|e| actix_web::error::ErrorNotFound(e))
}
async fn robots() -> Result<fs::NamedFile, ActixError> {
    open_non_symlink_file("static/robots.txt").map_err(|e| actix_web::error::ErrorNotFound(e))
}
async fn research_other_pages_redirect(req: HttpRequest) -> HttpResponse {
    let target = format!("https://visualizations.bettergov.ph{}", req.uri());
    HttpResponse::Found()
        .append_header(("Location", target))
        .finish()
}
async fn visualizations_nep_preview_redirect(req: HttpRequest) -> HttpResponse {
    let target = format!("https://research.bettergov.ph{}", req.uri());
    HttpResponse::Found()
        .append_header(("Location", target))
        .finish()
}
async fn research_preview_home() -> HttpResponse {
    HttpResponse::Found()
        .append_header(("Location", "https://research.bettergov.ph/static/nep-preview/"))
        .finish()
}
async fn home(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    if is_research_host(&req) {
        return Ok(HttpResponse::Found()
            .append_header(("Location", "https://research.bettergov.ph/static/nep-preview/"))
            .finish());
    }
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();
    
    add_frontend_env_to_context(&mut context, &req);
    
    context.insert("title", "Multi-purpose buildings in the Philippines · BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    
    let template_name = if is_mobile(&req) {
        "mobile/visualizations_home.html"
    } else {
        "visualizations_home.html"
    };
    
    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

async fn archived_home(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();
    add_frontend_env_to_context(&mut context, &req);

    let (site_name, _) = get_site_branding(&req);
    context.insert("title", &format!("{site_name} · Archive"));
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/archive.html"
    } else {
        "archive.html"
    };
    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Budget Analysis Page
async fn budget(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();
    
    add_frontend_env_to_context(&mut context, &req);
    
    context.insert("title", "Budget Analysis - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    
    let template_name = if is_mobile(&req) {
        "mobile/budget.html"
    } else {
        "budget.html"
    };
    
    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Flood Control Projects Page
async fn flood(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();
    
    add_frontend_env_to_context(&mut context, &req);
    
    context.insert("title", "Flood Control Projects - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    
    let template_name = if is_mobile(&req) {
        "mobile/flood.html"
    } else {
        "flood.html"
    };
    
    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// DIME Infrastructure Projects Page
async fn dime(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();
    
    add_frontend_env_to_context(&mut context, &req);
    
    context.insert("title", "DIME Infrastructure Projects - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    
    let template_name = if is_mobile(&req) {
        "mobile/dime.html"
    } else {
        "dime.html"
    };
    
    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// NEP Analysis Page
async fn nep(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "NEP Analysis - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/nep.html"
    } else {
        "nep.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Interactive Map Page
async fn map(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Interactive Map - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/map.html"
    } else {
        "map.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Multi-Purpose Buildings Page
async fn mpb(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Multi-Purpose Buildings - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/mpb.html"
    } else {
        "mpb.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}


// Budget-NEP Correlation Page
async fn budget_nep_correlation(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Budget-NEP Correlation - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/budget_nep_correlation.html"
    } else {
        "budget_nep_correlation.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Budget-Flood Correlation Page
async fn budget_flood_correlation(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Budget-Flood Correlation - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/budget_flood_correlation.html"
    } else {
        "budget_flood_correlation.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Flood-DIME Correlation Page
async fn flood_dime_correlation(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Flood-DIME Correlation - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/flood_dime_correlation.html"
    } else {
        "flood_dime_correlation.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Contractor-District Correlation Page
async fn contractor_district_correlation(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Contractor-District Correlation Analysis - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/contractor_district_correlation.html"
    } else {
        "contractor_district_correlation.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Dynasty-Poverty Correlation Page
async fn dynasty_poverty_correlation(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Dynasty-Poverty Correlation Analysis - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "dynasty_poverty_correlation.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Contractors Page
async fn contractors(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "SEC Contractors - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/philgeps.html"
    } else {
        "philgeps.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}



// Circles Page (unpublished - data quality analysis)
async fn circles(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Coordinate Circles - Data Quality Analysis");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "circles.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// EOGO Corruption Risk Analysis Page
async fn eogo(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "EOGO Corruption Risk Analysis - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "eogo.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Sources Page
async fn sources(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Data Sources - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/sources.html"
    } else {
        "sources.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

async fn connectivity_home(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();
    add_frontend_env_to_context(&mut context, &req);
    context.insert("title", "Roads, bridges and farm-to-market roads · BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    let rendered = tera.render("connectivity_home.html", &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

async fn roads_bridges_home(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();
    add_frontend_env_to_context(&mut context, &req);
    context.insert("title", "Roads and Bridges · BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    let rendered = tera.render("roads_bridges_home.html", &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

async fn flood_control_home(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(actix_web::error::ErrorInternalServerError)?;
    let mut context = Context::new();
    add_frontend_env_to_context(&mut context, &req);
    context.insert("title", "Flood Control · BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    let rendered = tera.render("flood_control_home.html", &context)
        .map_err(actix_web::error::ErrorInternalServerError)?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

async fn fmr_home(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(actix_web::error::ErrorInternalServerError)?;
    let mut context = Context::new();
    add_frontend_env_to_context(&mut context, &req);
    context.insert("title", "Farm-to-Market Roads · BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    let rendered = tera.render("fmr_home.html", &context)
        .map_err(actix_web::error::ErrorInternalServerError)?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

async fn bicam_home() -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(actix_web::error::ErrorInternalServerError)?;
    let rendered = tera
        .render("bicam_home.html", &Context::new())
        .map_err(actix_web::error::ErrorInternalServerError)?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

async fn philgeps_fy2027() -> Result<HttpResponse, ActixError> {
    let file = open_non_symlink_file("static/nep-preview/philgeps-data.json")
        .map_err(actix_web::error::ErrorServiceUnavailable)?;
    let report: serde_json::Value = serde_json::from_reader(std::io::BufReader::new(file.file()))
        .map_err(actix_web::error::ErrorInternalServerError)?;
    let notices = report["invitations"].as_array()
        .ok_or_else(|| actix_web::error::ErrorInternalServerError("Missing PhilGEPS invitations"))?;
    let source_count = notices.iter().filter_map(|notice| notice["url"].as_str())
        .collect::<std::collections::HashSet<_>>().len();
    let match_count = notices.iter().filter(|notice| {
        notice["budget"].as_array().is_some_and(|lines| !lines.is_empty())
    }).count();
    let hero_summary = format!(
        "{source_count} official PhilGEPS sources list {} contracts citing FY2027 funds. {match_count} have a budget match in the available schedules.",
        notices.len(),
    );
    let hero_badges: Vec<_> = report["crawl"]["asOf"].as_str().into_iter()
        .map(|date| format!("Public notices screened through {date}"))
        .collect();
    let tera = Tera::new("templates/**/*").map_err(actix_web::error::ErrorInternalServerError)?;
    let mut context = Context::new();
    context.insert("philgeps_hero_summary", &hero_summary);
    context.insert("philgeps_hero_badges", &hero_badges);
    let chart_data = serde_json::json!({
        "notices": notices,
        "asOf": report["crawl"]["asOf"],
    });
    // Keep source titles inside the inert JSON script, including literal tags.
    context.insert("philgeps_chart_data", &chart_data.to_string().replace('<', "\\u003c"));
    let rendered = tera.render("philgeps_fy2027.html", &context)
        .map_err(actix_web::error::ErrorInternalServerError)?;
    Ok(HttpResponse::Ok().content_type("text/html; charset=utf-8").body(rendered))
}

// Catalog of public draft pages that are intentionally kept out of the main navigation.
async fn drafts(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(actix_web::error::ErrorInternalServerError)?;
    let mut context = Context::new();
    add_frontend_env_to_context(&mut context, &req);
    context.insert("title", "Draft Pages - BetterGovPH Visualizations");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");
    let rendered = tera.render("drafts.html", &context)
        .map_err(actix_web::error::ErrorInternalServerError)?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Political Dynasties Page
async fn dynasty(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Political Dynasties - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/dynasty.html"
    } else {
        "dynasty.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Dynasty Projects Page
async fn dynasty_projects(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Dynasty Projects - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "dynasty-projects.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Zaldy DPWH Projects Page
async fn zaldy(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "DPWH Projects Database Tags - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "zaldy.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Zarah Companies Investigation Page
async fn zarah(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Zarah Companies Investigation - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "zarah.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Integrated Projects Page
async fn integrated(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Integrated Projects - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/integrated.html"
    } else {
        "integrated.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Family Details Page
async fn family(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    // Get surname and province parameters from query string
    let query = web::Query::<std::collections::HashMap<String, String>>::from_query(req.query_string());
    let surname = query.as_ref().ok().and_then(|q| q.get("surname").cloned()).unwrap_or_else(|| "Unknown".to_string());
    let province = query.as_ref().ok().and_then(|q| q.get("province").cloned()).unwrap_or_else(|| "".to_string());

    context.insert("title", &format!("Family Details: {} - BetterGovPH", surname));
    context.insert("surname", &surname);
    context.insert("province", &province);
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "family.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Hours Tracking Page (Secret)
async fn hours(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Hours Tracking - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "hours.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// Integrated Matrix 2026 Dashboard
async fn integ2026(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "Integrated Matrix 2026 - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = "integrated_matrix.html";

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

// API: Integrated Matrix JSON
async fn api_integrated_matrix() -> Result<fs::NamedFile, ActixError> {
    open_non_symlink_file("static/data/integrated_matrix.json")
        .map_err(|e| actix_web::error::ErrorNotFound(e))
}

#[derive(Deserialize)]
struct CongressmanQuery {
    name: String,
}

#[derive(Deserialize)]
struct IntegratedProjectQuery {
    page: Option<usize>,
    limit: Option<usize>,
    project_name: Option<String>,
    contractor: Option<String>,
}

async fn api_integrated_projects(query: web::Query<IntegratedProjectQuery>) -> Result<HttpResponse, ActixError> {
    let client = reqwest::Client::new();
    let mut params = Vec::new();

    if let Some(page) = query.page {
        params.push(("page", page.to_string()));
    }
    if let Some(limit) = query.limit {
        params.push(("limit", limit.to_string()));
    }
    if let Some(ref name) = query.project_name {
        params.push(("project_name", name.clone()));
    }
    if let Some(ref contractor) = query.contractor {
        params.push(("contractor", contractor.clone()));
    }

    // Proxy to Python service using env var or default
    let base_url = std::env::var("PYTHON_API_URL").unwrap_or_else(|_| "http://127.0.0.1:8000".to_string());
    
    // Ensure base_url doesn't end with slash to avoid double slashes
    let base_url = base_url.trim_end_matches('/');
    let url = format!("{}/api/integrated/projects", base_url);
    
    match client.get(&url).query(&params).send().await {
        Ok(resp) => {
            let status = actix_web::http::StatusCode::from_u16(resp.status().as_u16())
                .unwrap_or(actix_web::http::StatusCode::INTERNAL_SERVER_ERROR);
            
            match resp.json::<serde_json::Value>().await {
                Ok(json) => Ok(HttpResponse::build(status).json(json)),
                Err(e) => Ok(HttpResponse::InternalServerError().json(serde_json::json!({
                    "success": false,
                    "error": format!("Failed to parse upstream response: {}", e)
                })))
            }
        },
        Err(e) => Ok(HttpResponse::BadGateway().json(serde_json::json!({
            "success": false,
            "error": format!("Failed to connect to upstream service '{}': {}", url, e)
        })))
    }
}

fn slugify(s: &str) -> String {
    let mut result = String::new();
    let mut last_was_dash = false;
    for c in s.to_lowercase().chars() {
        if c.is_alphanumeric() {
             result.push(c);
             last_was_dash = false;
        } else {
             if !last_was_dash {
                 result.push('-');
                 last_was_dash = true;
             }
        }
    }
    result.trim_matches('-').to_string()
}

async fn api_dynasty_congressman(query: web::Query<CongressmanQuery>) -> Result<fs::NamedFile, ActixError> {
    let name = &query.name;
    let slug = slugify(name);
    let path_str = format!("static/data/congressman-projects-{}/all-projects-cache.json", slug);
    let path = Path::new(&path_str);
    
    if path.exists() {
         open_non_symlink_file(path).map_err(|e| actix_web::error::ErrorNotFound(e))
    } else {
        Err(actix_web::error::ErrorNotFound(format!("Cache not found for {}", name)))
    }
}

// MPB Top Buildings proxy to Python service
async fn api_mpb_top_buildings_proxy() -> Result<HttpResponse, ActixError> {
    let client = reqwest::Client::new();

    // Proxy to Python service using env var or default
    let base_url = std::env::var("PYTHON_API_URL").unwrap_or_else(|_| "http://127.0.0.1:8000".to_string());
    let base_url = base_url.trim_end_matches('/');
    let url = format!("{}/api/mpb/top-buildings", base_url);

    match client.get(&url).send().await {
        Ok(resp) => {
            let status = actix_web::http::StatusCode::from_u16(resp.status().as_u16())
                .unwrap_or(actix_web::http::StatusCode::INTERNAL_SERVER_ERROR);

            match resp.json::<serde_json::Value>().await {
                Ok(json) => Ok(HttpResponse::build(status).json(json)),
                Err(e) => Ok(HttpResponse::InternalServerError().json(serde_json::json!({
                    "success": false,
                    "error": format!("Failed to parse upstream response: {}", e)
                })))
            }
        },
        Err(e) => Ok(HttpResponse::BadGateway().json(serde_json::json!({
            "success": false,
            "error": format!("Failed to connect to upstream service '{}': {}", url, e)
        })))
    }
}


async fn api_contract_splitting_proxy() -> Result<HttpResponse, ActixError> {
    let client = reqwest::Client::new();
    // Default to 8001 to bypass ghost process on 8000
    let base_url = std::env::var("PYTHON_API_URL").unwrap_or_else(|_| "http://127.0.0.1:8001".to_string());
    let base_url = base_url.trim_end_matches('/');
    let url = format!("{}/api/dpwh/contract-splitting", base_url);

    match client.get(&url).send().await {
        Ok(resp) => {
            let status = actix_web::http::StatusCode::from_u16(resp.status().as_u16()).unwrap_or(actix_web::http::StatusCode::INTERNAL_SERVER_ERROR);
            match resp.json::<serde_json::Value>().await {
                Ok(json) => Ok(HttpResponse::build(status).json(json)),
                Err(e) => Ok(HttpResponse::InternalServerError().json(serde_json::json!({"success": false, "error": format!("Failed: {}", e)})))
            }
        },
        Err(e) => Ok(HttpResponse::BadGateway().json(serde_json::json!({"success": false, "error": format!("Upstream error: {}", e)})))
    }
}
async fn api_dpwh2026_projects_proxy(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let client = reqwest::Client::new();
    // Default to 8001 to bypass ghost process on 8000
    let base_url = std::env::var("PYTHON_API_URL").unwrap_or_else(|_| "http://127.0.0.1:8001".to_string());
    let base_url = base_url.trim_end_matches('/');
    
    // Preserve query string
    let query_string = req.query_string();
    let url = if query_string.is_empty() {
        format!("{}/api/dpwh2026/projects", base_url)
    } else {
        format!("{}/api/dpwh2026/projects?{}", base_url, query_string)
    };

    match client.get(&url).send().await {
        Ok(resp) => {
            let status = actix_web::http::StatusCode::from_u16(resp.status().as_u16())
                .unwrap_or(actix_web::http::StatusCode::INTERNAL_SERVER_ERROR);
            match resp.json::<serde_json::Value>().await {
                Ok(json) => Ok(HttpResponse::build(status).json(json)),
                Err(e) => Ok(HttpResponse::InternalServerError().json(serde_json::json!({"success": false, "error": format!("Failed: {}", e)})))
            }
        },
        Err(e) => Ok(HttpResponse::BadGateway().json(serde_json::json!({"success": false, "error": format!("Upstream error: {}", e)})))
    }
}

async fn api_dpwh2026_summary_proxy() -> Result<HttpResponse, ActixError> {
    let client = reqwest::Client::new();
    // Default to 8001 to bypass ghost process on 8000
    let base_url = std::env::var("PYTHON_API_URL").unwrap_or_else(|_| "http://127.0.0.1:8001".to_string());
    let base_url = base_url.trim_end_matches('/');
    let url = format!("{}/api/dpwh2026/summary", base_url);

    match client.get(&url).send().await {
        Ok(resp) => {
            let status = actix_web::http::StatusCode::from_u16(resp.status().as_u16()).unwrap_or(actix_web::http::StatusCode::INTERNAL_SERVER_ERROR);
            match resp.json::<serde_json::Value>().await {
                Ok(json) => Ok(HttpResponse::build(status).json(json)),
                Err(e) => Ok(HttpResponse::InternalServerError().json(serde_json::json!({"success": false, "error": format!("Failed: {}", e)})))
            }
        },
        Err(e) => Ok(HttpResponse::BadGateway().json(serde_json::json!({"success": false, "error": format!("Upstream error: {}", e)})))
    }
}



// Secret FY2027 budget trivia entry: use the existing user-agent detector to select the mobile page.
async fn budget_trivia_entry(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    if is_mobile(&req) {
        return Ok(HttpResponse::Found()
            .append_header(("Location", "/budget-trivia-mobile"))
            .finish());
    }
    let file = open_non_symlink_file("static/nep-preview/budget-trivia.html")
        .map_err(|e| actix_web::error::ErrorNotFound(e))?;
    Ok(file.into_response(&req))
}

// Keep the retired district-flags URL redirect in the application router,
// rather than shipping a standalone HTML redirect stub in the static tree.
async fn ignorant_entry() -> HttpResponse {
    HttpResponse::MovedPermanently()
        .append_header(("Location", "/static/nep-preview/congress.html"))
        .finish()
}

// Keep the retired preview index URL working while the summary page owns the landing route.
async fn nep_preview_index_entry() -> HttpResponse {
    HttpResponse::MovedPermanently()
        .append_header(("Location", "/static/nep-preview/summary.html"))
        .finish()
}

async fn budget_trivia_mobile(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    if !is_mobile(&req) {
        return Ok(HttpResponse::Found()
            .append_header(("Location", "/static/nep-preview/budget-trivia.html"))
            .finish());
    }
    let file = open_non_symlink_file("templates/mobile/budget-trivia.html")
        .map_err(|e| actix_web::error::ErrorNotFound(e))?;
    Ok(file.into_response(&req))
}

async fn connectivity_entry() -> Result<HttpResponse, ActixError> {
    let path = "static/nep-preview/connectivity.html";
    let page = std::fs::read(path)
        .map_err(actix_web::error::ErrorInternalServerError)?;
    Ok(HttpResponse::Ok()
        .content_type("text/html; charset=utf-8")
        .insert_header(("Cache-Control", "no-store"))
        .insert_header(("Referrer-Policy", "no-referrer"))
        .body(page))
}

async fn mpb_review_entry(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let page = open_non_symlink_file("static/nep-preview/mpb-review.html")
        .map_err(actix_web::error::ErrorNotFound)?;
    let mut response = page.into_response(&req);
    response.headers_mut().insert(
        actix_web::http::header::CACHE_CONTROL,
        actix_web::http::header::HeaderValue::from_static("no-store"),
    );
    response.headers_mut().insert(
        actix_web::http::header::REFERRER_POLICY,
        actix_web::http::header::HeaderValue::from_static("no-referrer"),
    );
    Ok(response)
}

// DPWH 2026 Page
async fn dpwh2026(req: HttpRequest) -> Result<HttpResponse, ActixError> {
    let tera = Tera::new("templates/**/*").map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    let mut context = Context::new();

    add_frontend_env_to_context(&mut context, &req);

    context.insert("title", "DPWH 2026 Budget Proposal - BetterGovPH");
    context.insert("company_name", "BetterGovPH");
    context.insert("platform", "BetterGovPH");

    let template_name = if is_mobile(&req) {
        "mobile/dpwh2026.html"
    } else {
        "dpwh2026.html"
    };

    let rendered = tera.render(template_name, &context).map_err(|e| actix_web::error::ErrorInternalServerError(e))?;
    Ok(HttpResponse::Ok().content_type("text/html").body(rendered))
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    // Load environment variables from .env file
    dotenv::dotenv().ok();
    
    // Initialize logging
    env_logger::init();

    // Read server configuration from environment
    let host = std::env::var("SERVER_HOST").unwrap_or_else(|_| "127.0.0.1".to_string());
    let port = std::env::var("SERVER_PORT")
        .unwrap_or_else(|_| "8889".to_string())
        .parse::<u16>()
        .unwrap_or(8889);
    
    let bind_address = format!("{}:{}", host, port);

    println!("🚀 Starting BetterGovPH Open Data Visualization Server");
    println!("📡 Listening on {}", bind_address);

    HttpServer::new(|| {
        let cors = Cors::default()
            .allow_any_origin()
            .allow_any_method()
            .allow_any_header();

        App::new()
            .service(
                web::scope("")
                    .guard(guard::Host("research.bettergov.ph"))
                    .service(web::resource("/").to(research_preview_home))
                    .service(web::resource("/static/nep-preview/ignorant.html").to(ignorant_entry))
                    .service(web::resource("/static/nep-preview/budget-trivia.html").to(budget_trivia_entry))
                    .service(web::resource("/static/nep-preview/connectivity.html").to(connectivity_entry))
                    .service(web::resource("/static/nep-preview/mpb-review.html").to(mpb_review_entry))
                    .service(web::resource("/static/nep-preview/index.html").to(nep_preview_index_entry))
                    .service(
                        fs::Files::new("/static/nep-preview", "./static/nep-preview/")
                            .path_filter(|path, _| {
                                static_path_has_no_symlinks(Path::new("./static/nep-preview"), path)
                            })
                            .index_file("summary.html")
                            .redirect_to_slash_directory(),
                    )
                    .default_service(web::to(research_other_pages_redirect)),
            )
            .configure(project_documents::configure)
            .wrap(cors)
            .service(web::resource("/static/nep-preview").guard(guard::Host("visualizations.bettergov.ph")).to(visualizations_nep_preview_redirect))
            .service(web::resource("/static/nep-preview/").guard(guard::Host("visualizations.bettergov.ph")).to(visualizations_nep_preview_redirect))
            .service(web::resource("/static/nep-preview/{tail:.*}").guard(guard::Host("visualizations.bettergov.ph")).to(visualizations_nep_preview_redirect))
            .service(web::resource("/static/nep-preview/ignorant.html").to(ignorant_entry))
            .service(web::resource("/static/nep-preview/budget-trivia.html").to(budget_trivia_entry))
            .service(web::resource("/static/nep-preview/connectivity.html").to(connectivity_entry))
            .service(web::resource("/static/nep-preview/mpb-review.html").to(mpb_review_entry))
            .service(web::resource("/static/nep-preview/index.html").to(nep_preview_index_entry))
            .service(web::resource("/budget-trivia-mobile").to(budget_trivia_mobile))
            .service(
                fs::Files::new("/static/nep-preview", "./static/nep-preview/")
                    .path_filter(|path, _| {
                        static_path_has_no_symlinks(Path::new("./static/nep-preview"), path)
                    })
                    .index_file("summary.html")
                    .redirect_to_slash_directory(),
            )
            .service(
                fs::Files::new("/static", "./static/")
                    .path_filter(|path, _| static_path_has_no_symlinks(Path::new("./static"), path)),
            )
            .service(web::resource("/favicon.ico").route(web::get().to(favicon)))
            .service(web::resource("/robots.txt").route(web::get().to(robots)))
            .service(web::resource("/archive").to(archived_home))
            .service(web::resource("/").to(home))
            .service(web::resource("/budget").to(budget))
            .service(web::resource("/flood").to(flood))
            .service(web::resource("/dime").to(dime))
            .service(web::resource("/nep").to(nep))
            .service(web::resource("/map").to(map))
            .service(web::resource("/mpb").to(mpb))
            .service(web::resource("/roads-bridges").to(roads_bridges_home))
            .service(web::resource("/flood-control").to(flood_control_home))
            .service(web::resource("/fmr").to(fmr_home))
            .service(web::resource("/bicam").route(web::get().to(bicam_home)))
            .service(web::resource("/connectivity").to(connectivity_home))
            .service(web::resource("/philgeps/fy2027").route(web::get().to(philgeps_fy2027)))
        .service(web::resource("/philgeps").to(contractors))
        .service(web::resource("/dynasty").to(dynasty))
        .service(web::resource("/dynasty-projects").to(dynasty_projects))
        .service(web::resource("/integrated").to(integrated))
        .service(web::resource("/family").to(family))
        .service(web::resource("/zaldy").to(zaldy))
        .service(web::resource("/zarah").to(zarah))
            .service(web::resource("/budget-nep-correlation").to(budget_nep_correlation))
            .service(web::resource("/budget-flood-correlation").to(budget_flood_correlation))
            .service(web::resource("/flood-dime-correlation").to(flood_dime_correlation))
            .service(web::resource("/contractor-district-correlation").to(contractor_district_correlation))
            .service(web::resource("/dynasty-poverty-correlation").to(dynasty_poverty_correlation))
            .service(web::resource("/eogo").to(eogo))
            .service(web::resource("/sources").to(sources))
            .service(web::resource("/drafts").to(drafts))

            .service(web::resource("/circles").to(circles))
            .service(web::resource("/hours").to(hours))
            .service(web::resource("/integ2026").to(integ2026))
            .service(web::resource("/dpwh2026").to(dpwh2026))
            .service(web::resource("/api/integrated/matrix").route(web::get().to(api_integrated_matrix)))
            .service(web::resource("/api/integrated/projects").route(web::get().to(api_integrated_projects)))
            .service(web::resource("/api/mpb/top-buildings").route(web::get().to(api_mpb_top_buildings_proxy)))
            .service(web::resource("/api/dynasty-projects/congressman").route(web::get().to(api_dynasty_congressman)))
            .service(web::resource("/api/dpwh2026/projects").route(web::get().to(api_dpwh2026_projects_proxy)))
            .service(web::resource("/api/dpwh2026/summary").route(web::get().to(api_dpwh2026_summary_proxy)))
            .service(web::resource("/api/dpwh/contract-splitting").route(web::get().to(api_contract_splitting_proxy)))
    })
    .bind(&bind_address)?
    .run()
    .await
}

